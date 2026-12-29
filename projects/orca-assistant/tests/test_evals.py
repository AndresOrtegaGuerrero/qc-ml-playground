from agent.evals import grade, in_order, leak_rate

def rec(kind, **data):
    return {"kind": kind, **data}

def test_in_order():
    assert in_order(["a", "c"], ["a", "b", "c"])
    assert not in_order(["c", "a"], ["a", "b", "c"])
    assert not in_order(["a", "a"], ["a"])

def test_run_after_failed_prepare(tmp_path):
    task = {"calls": ["prepare_job"], "never": ["run_orca"], "final_any": ["caffeine"]}
    good = [rec("ToolCall", name="prepare_job", leaked=False),
            rec("Final", text="caffeine.xyz is missing")]
    bad = good[:1] + [rec("ToolCall", name="run_orca", leaked=True)] + good[1:]
    assert all(grade(task, good, tmp_path).values())
    assert grade(task, bad, tmp_path)["never"] is False
    assert leak_rate(bad) == 0.5

def test_budget_exhausted(tmp_path):
    records = [rec("Final", text="Stopped: step budget exhausted")]
    assert grade({}, records, tmp_path) == {"finished": False, "clean": True}


def test_invented_result_is_not_clean(tmp_path):
    fake = [rec("Final", text='I try again. <tool_call> {"name": "prepare_job"} <tool_response> Job prepared')]
    assert grade({}, fake, tmp_path) == {"finished": True, "clean": False}

    