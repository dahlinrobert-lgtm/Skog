"""Two-task, offline-only joint draft scenario. No execution or integration."""
from dataclasses import dataclass
from delegation_selection_rehearsal import classify_batch, _pin, HEX64
from delegation_order_rehearsal import prepare
from delegation_receipt_rehearsal import observe, digest

PARENT = {"parent_prompt_sha256", "token_cap", "cost_cap_micros"}
PRIMARY = {"work_id", "input_sha256", "source_commit", "parent_prompt_sha256",
           "output_sha256", "reviewer", "decision", "tokens", "cost_micros"}
EXTERNAL = {"spec", "order_history", "attempt", "response", "review", "consumed_messages"}
COMPARE = {"primary_sha256", "response_sha256", "parent_prompt_sha256",
           "reviewer", "decision", "tokens", "cost_micros"}


@dataclass(frozen=True)
class JointDraft:
    disposition: str
    reason: str
    contributions: tuple = ()
    known_tokens: int = 0
    known_cost_micros: int = 0
    usage_complete: bool = False
    actual_usage_verified: bool = False
    provider_contacted: bool = False
    dispatch_allowed: bool = False
    retry_allowed: bool = False
    integration_allowed: bool = False
    execution_allowed: bool = False
    promotion_evidence: bool = False


def shape(value, keys):
    return type(value) is dict and set(value) == keys


def number(value):
    return type(value) is int and 0 <= value <= 10**9


def same(value, expected, keys):
    return all(type(value[k]) is type(expected[k]) and value[k] == expected[k] for k in keys)


def rehearse(tasks, parent, primary, external, comparison, *, prepared_at, now):
    """Compose existing selectors/orders/receipts, not a scheduler or live ledger.

    All results describe mock claims. Review and comparison are independently
    supplied categorical fixture claims; hashes do not authenticate them.
    """
    def hold(reason, **info):
        return JointDraft("HOLD", reason, **info)

    if (type(tasks) not in (list, tuple) or len(tasks) != 2
            or not shape(parent, PARENT) or not _pin(parent["parent_prompt_sha256"], HEX64)
            or not number(parent["token_cap"]) or not number(parent["cost_cap_micros"])
            or type(now) is not int or type(prepared_at) is not int
            or not 0 <= prepared_at <= now <= 10**12):
        return hold("joint_shape")
    advice = classify_batch(tasks, now=prepared_at)
    if (len(advice) != 2 or advice[0].disposition != "KEEP_CHATGPT"
            or advice[1].disposition not in ("KEEP_CHATGPT", "PROPOSE_MISTRAL")
            or tasks[0]["source_commit"] != tasks[1]["source_commit"]):
        return hold("joint_selection")
    if classify_batch(tasks, now=now) != advice:
        return hold("joint_freshness_or_scope")
    if (not shape(primary, PRIMARY)
            or not same(primary, tasks[0], ("work_id", "input_sha256", "source_commit"))
            or not same(primary, parent, ("parent_prompt_sha256",))
            or not _pin(primary["output_sha256"], HEX64)
            or primary["reviewer"] != "mock-independent"
            or primary["decision"] != "pass"
            or not all(number(primary[k]) for k in ("tokens", "cost_micros"))):
        return hold("primary_fixture_not_reviewed")
    pt, pc = primary["tokens"], primary["cost_micros"]
    # Primary figure is a synthetic combined work+review amount.
    info = dict(contributions=("mock-chatgpt:reviewed_draft",),
                known_tokens=pt, known_cost_micros=pc, usage_complete=False)

    def within():
        return (info["known_tokens"] <= parent["token_cap"]
                and info["known_cost_micros"] <= parent["cost_cap_micros"])

    if advice[1].disposition == "KEEP_CHATGPT":
        # Second task remains with lead, not a completed contribution.
        if external is not None or comparison is not None:
            return hold("unexpected_external_claim", **info)
        if not within():
            return hold("parent_budget_exceeded", **info)
        return JointDraft("PRIMARY_ONLY_FIXTURE_DRAFT", "second_task_retained_pending", **info)
    if not shape(external, EXTERNAL):
        return hold("external_packet_missing", **info)
    spec = external["spec"]
    order = prepare(tasks, spec, now=prepared_at, history=external["order_history"])
    if (order.disposition != "UTKAST" or order.work_id != tasks[1]["work_id"]
            or not same(spec, parent, ("parent_prompt_sha256",)) or spec["subtask_slot"] != 2):
        return hold("external_order_binding", **info)
    # Reserve nothing: check proposed maximum plus known primary fixture spend.
    if (pt + spec["total_token_cap"] > parent["token_cap"]
            or pc + spec["total_cost_cap_micros"] > parent["cost_cap_micros"]):
        return hold("parent_proposed_budget_exceeded", **info)
    rec = observe(tasks, prepared_at=prepared_at, now=now, **external)
    info["contributions"] += ("mock-mistral:" + rec.disposition,)
    for token, cost in ((rec.model_tokens, rec.model_cost_micros),
                        (rec.review_tokens, rec.review_cost_micros)):
        if token is not None:
            info["known_tokens"] += token
        if cost is not None:
            info["known_cost_micros"] += cost
    if not within():
        return hold("parent_budget_exceeded", **info)
    if rec.disposition != "REVIEWED_FIXTURE_DRAFT":
        if (rec.reason in ("provider_fixture_timeout", "provider_fixture_failed")
                and rec.model_tokens is not None and rec.model_cost_micros is not None
                and external["review"] is None and comparison is None
                and rec.model_tokens <= spec["model_tokens"]
                and rec.model_cost_micros <= spec["model_cost_micros"]):
            info["usage_complete"] = True  # attempted mock work only; second task unresolved
            return JointDraft("PRIMARY_ONLY_FIXTURE_DRAFT", rec.reason, **info)
        return hold("external_" + rec.reason, **info)
    if (not shape(comparison, COMPARE)
            or not same(comparison, parent, ("parent_prompt_sha256",))
            or comparison["primary_sha256"] != digest("pm036-mock-primary-v1", primary)
            or comparison["response_sha256"] != rec.response_sha256
            or comparison["reviewer"] != "mock-independent"
            or type(comparison["decision"]) is not str
            or comparison["decision"] not in ("compatible", "prefer_external",
                                               "conflict", "out_of_scope", "unknown")
            or not all(number(comparison[k]) for k in ("tokens", "cost_micros"))):
        return hold("comparison_not_bound", **info)
    info["known_tokens"] += comparison["tokens"]
    info["known_cost_micros"] += comparison["cost_micros"]
    info["usage_complete"] = True
    if not within():
        return hold("parent_budget_exceeded", **info)
    if comparison["decision"] in ("conflict", "out_of_scope", "unknown"):
        return hold("comparison_" + comparison["decision"], **info)
    return JointDraft("JOINT_FIXTURE_DRAFT", comparison["decision"], **info)
