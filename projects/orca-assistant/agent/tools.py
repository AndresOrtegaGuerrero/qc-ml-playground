
from pathlib import Path
from rag.retrieve import retrieve
from inputs.generate import generate
from inputs.adapter import render
import re
import subprocess
import shutil
from agent.results import ToolOutput, ToolRetry
from opi.output.core import Output
from pymatgen.io.xyz import XYZ 

RUNS = Path("runs")
ORCA = shutil.which("orca")
STRUCTURES = Path("structures")

def search_manual(query: str, k: int =5) -> str:
    """Search the ORCA 6.1.1 manual. Use for keyword syntax , block options, and defaults"""
    return "\n\n".join(f"[p{ans['page']} {ans['heading']}]\n{ans['text']}" for ans in retrieve(query, k))


def validate_xyz(path:Path, min_dist=0.5) -> str:
    try:
        declared = int(path.read_text().split()[0])
        frames = XYZ.from_file(path).all_molecules
    except (ValueError, IndexError) as e:
        raise ValueError(f"{path.name} is not a readable xyz file ({e}). Ask the user for a correct file")

    if len(frames) !=1 :
        raise ValueError(f"{path.name} has {len(frames)} frames; ask the user for a file with one geometry")

    mol = frames[0]

    if len(mol) != declared:
        raise ValueError(f"{path.name} declare {declared} atoms but {len(mol)} were read. Ast the user for a correct file")

    if not mol.is_valid(tol=min_dist):
        raise ValueError(f"{path.name} has atoms closer than {min_dist} Ang. Ask the user to check the geometry")

    return f"{mol.composition.formula}, {len(mol)} atoms"


def find_structure(name:str) -> Path:
    stem = Path(name).name
    for candidate in (stem, f"{stem}.xyz"):
        if (path := STRUCTURES/candidate).is_file():
            return path
    raise FileNotFoundError(f"Structure '{name}' is not in {STRUCTURES} "
                            "Ask the user which file to use, or to add it.")

def tail(text, lines=20, width=200):
    return "\n".join(line[:width] for line in text.splitlines()[-lines:])

def run_orca(name: str, timeout_min: int = 30) -> ToolOutput:
    """Run ORCA locally on an input created by prepare_job. name: the job name used"""
    wd = job_dir(name)
    out = wd / f"{name}.out"

    if not (wd / f"{name}.inp").exists():
        raise ToolRetry(f"No input found for '{name}'. Call prepare_job first")

    try:
        with out.open("w") as f:
            subprocess.run([ORCA, f"{name}.inp"], cwd=wd, stdout=f, stderr=subprocess.STDOUT, timeout=timeout_min*60)
    except subprocess.TimeoutExpired:
        return ToolOutput("failed", f"TIMEOUT after {timeout_min} min. Partial output in {out}", [str(out)])

    text = out.read_text(errors="replace")
    out.write_text(text)                      # OPI crashes on bytes that are not UTF-8
    result = Output(name, working_dir=wd, version_check=False)
    finished, problem = result.terminated_normally(), result.error_message()

    if finished and not problem:
        matches = re.findall(r"FINAL SINGLE POINT ENERGY\s+([-+]?\d+\.\d+)", text)
        energy = float(matches[-1]) if matches else None
        return ToolOutput("ok", f"OK. Final energy: {energy} a.u", [str(out)])

    summary = f"Calculation FAILED: {problem or 'ORCA stopped without a known error'}. There is no valid result.\nFull output: {out}"
    if not finished:
        summary += f"\nLast lines:\n{tail(text)}"
    return ToolOutput("failed", summary, [str(out)])

def job_dir(name:str) -> Path:
    name = sanitise_name(name)
    return RUNS / name

def sanitise_name(name: str) -> str:
    if not isinstance(name, str):
        raise ToolRetry("Name must be a string")

    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ToolRetry("Invalid name: use only letters, digits, _ and -")

    return name

def make_tools(request:str) -> dict:
    """Tools for one user request; prepare_job is bound to the user's own words."""

    cache = {}

    def build():
        if "inp" not in cache:
            inp, _, errors, _ = generate(request)
            if inp is None:
                raise ValueError(f"Generation failed after {len(errors)} attempts. Last error:\n{errors[-1]}")
            cache["inp"] = inp
        return cache["inp"]

    def draft_input() -> str:
        """Show the ORCA input for the request without creating a job. Use when the user wants to see or get an input and no calculation is run."""
        return render(build())

    def prepare_job(name: str) -> str:
        """Create a runnable job folder with the input and its structure file. Use before run_orca.
        name: short job name, used for the folder and file"""
        name = sanitise_name(name)
        inp = build().model_copy(deep=True)
        src = find_structure(inp.molecule.xyzfile) if inp.molecule.xyzfile else None
        summary = validate_xyz(src) if src else "inline coordinates"
        wd = RUNS / name
        wd.mkdir(parents=True, exist_ok=True)
        if src:
            inp.molecule.xyzfile = shutil.copy(src, wd)
        path = wd / f"{name}.inp"
        text = render(inp, working_dir=wd, strict=True).rstrip() + "\n"
        path.write_text(text)
        return f"Wrote {path}\nStructure: {summary}\n{text}"


    return {f.__name__: f for f in (search_manual, draft_input, prepare_job, run_orca)}

