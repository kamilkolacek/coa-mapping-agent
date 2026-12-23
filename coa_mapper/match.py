"""Rule matching: give every source account a target, a score, a reason and flags.

The steps, in order, for each source account:
  1. Approved mapping from an earlier period  -> score 1.00
  2. Suspense-style account                   -> left unmapped, SUSPENSE flag
  3. Exact name or synonym match, same type   -> score 0.95
  4. Name and description similarity          -> score 0.50 to 0.89, top three kept
Then two penalties: minus 0.30 if the account types disagree, minus 0.10 if the
balance sits on the wrong side for the target (a credit in a debit account).
Anything still under 0.80 is left for Claude Code's judgment step (stage 3).

The account NUMBER is never compared with the target's number.
"""
import csv
import difflib
import re
from pathlib import Path

from .data import DATA_DIR, read_csv

# Scores from the spec.
APPROVED_SCORE = 1.00
EXACT_SCORE = 0.95
SIMILARITY_LOW, SIMILARITY_HIGH = 0.50, 0.89
TYPE_PENALTY = 0.30
SIGN_PENALTY = 0.10
REVIEW_BELOW = 0.80        # LOW_CONFIDENCE under this score
CLOSE_CALL_GAP = 0.10      # CLOSE_CALL when the top two are this close

SUSPENSE_WORDS = ["suspense", "ask my accountant", "uncategorized", "uncategorised"]

# Small words that tell us nothing about what an account is.
STOP_WORDS = {"and", "of", "the", "a", "an", "to", "for", "other", "not", "or",
              "account", "accounts", "at", "on", "in", "due", "within", "than"}


# ---------------------------------------------------------------- text helpers

def normalize(text):
    """Lower case, '&' -> 'and', drop apostrophes, other punctuation -> spaces."""
    text = text.lower().replace("&", " and ").replace("'", "").replace("\u2019", "")
    text = re.sub(r"[^a-z0-9/]+", " ", text)
    return " ".join(text.split())


def apply_synonyms(text, synonyms):
    """Replace whole-word terms from synonyms.csv, longest terms first.
    'trade debtors' -> 'accounts receivable', 'vat liability' -> 'sales tax liability'."""
    text = " " + text + " "
    for term, means in synonyms:
        text = text.replace(" " + term + " ", " " + means + " ")
    return text.strip()


def stem(word):
    """Very small stemmer so 'loans' matches 'loan' and 'taxes' matches 'tax'."""
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("xes"):
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def tokens(text):
    """The set of meaningful, stemmed words in a normalized text."""
    return {stem(w) for w in text.split() if w not in STOP_WORDS}


# ---------------------------------------------------------------- loaders

def load_synonyms(path=DATA_DIR / "synonyms.csv"):
    """(term, means) pairs, normalized, longest term first so phrases win."""
    pairs = [(normalize(r["term"]), normalize(r["means"])) for r in read_csv(path)]
    return sorted(pairs, key=lambda p: -len(p[0]))


def load_materiality(path=DATA_DIR / "materiality.csv"):
    """{entity_id: materiality amount}. Missing file -> no MATERIAL flags."""
    if not Path(path).exists():
        return {}
    return {r["entity_id"]: float(r["materiality"]) for r in read_csv(path)}


def load_approved(path=DATA_DIR / "approved_mappings.csv"):
    """{(entity_id, account_number): target_id} from earlier, reviewed periods.
    Missing file (the first period) -> empty dict."""
    if not Path(path).exists():
        return {}
    return {(r["entity_id"], r["account_number"]): r["target_id"] for r in read_csv(path)}


# ---------------------------------------------------------------- the checks

def types_agree(source_type, target_type):
    """Same type, or an 'Other' income/expense account on either side.
    (Source ranges call 7000-7999 'Other'; the target's 7100 is 'Other' too.)"""
    if source_type == target_type:
        return True
    income_statement = {"Revenue", "Expense", "Other"}
    return "Other" in (source_type, target_type) and {source_type, target_type} <= income_statement


def moves_to_non_operating(source_type, target):
    """True when an operating Revenue or Expense account lands in the target's
    'Other' (non-operating) account, e.g. Other Income -> Other income and
    expense, net. Allowed, but worth a look, so it gets the TYPE_MISMATCH flag."""
    return source_type in ("Revenue", "Expense") and target["account_type"] == "Other"


def wrong_side(balance, target):
    """True when a balance sits on the wrong side for the target, such as an
    overdrawn bank (credit) in Cash (normally debit). Zero balances are never
    wrong. A net 'Other' account can carry either sign, so it is never wrong."""
    if balance == 0 or target["account_type"] == "Other":
        return False
    if target["normal_balance"] == "Debit":
        return balance < 0
    return balance > 0


def is_suspense(account):
    name = normalize(account["account_name"])
    return account["source_type"] == "Suspense" or any(w in name for w in SUSPENSE_WORDS)


def similarity(source_text, target, synonyms):
    """0 to 1: how well a source name fits one target account.

    Half the weight: share of the source's words found in the target's NAME.
    A quarter: share found in the target's DESCRIPTION.
    A quarter: difflib's character-level likeness of the two names."""
    target_name = apply_synonyms(normalize(target["account_name"]), synonyms)
    target_desc = apply_synonyms(normalize(target["description"]), synonyms)
    src = tokens(source_text)
    if not src:
        return 0.0
    in_name = len(src & tokens(target_name)) / len(src)
    in_desc = len(src & tokens(target_desc)) / len(src)
    chars = difflib.SequenceMatcher(None, source_text, target_name).ratio()
    return 0.5 * in_name + 0.25 * in_desc + 0.25 * chars


def score_candidates(account, targets, synonyms):
    """Every target with its similarity score (0.50-0.89) and penalties,
    best first."""
    source_text = apply_synonyms(normalize(account["account_name"]), synonyms)
    scored = []
    for t in targets:
        score = SIMILARITY_LOW + (SIMILARITY_HIGH - SIMILARITY_LOW) * similarity(source_text, t, synonyms)
        if not types_agree(account["source_type"], t["account_type"]):
            score -= TYPE_PENALTY
        if wrong_side(account["balance"], t):
            score -= SIGN_PENALTY
        scored.append({"target_id": t["account_id"], "target_name": t["account_name"],
                       "score": round(score, 3)})
    return sorted(scored, key=lambda c: -c["score"])


def exact_match(account, targets, synonyms):
    """A target of the same type whose name equals the source name, either as
    written or after the synonym list (Trade Debtors -> Accounts receivable)."""
    name = normalize(account["account_name"])
    for candidate_name in (name, apply_synonyms(name, synonyms)):
        for t in targets:
            if normalize(t["account_name"]) == candidate_name and types_agree(account["source_type"], t["account_type"]):
                return t
    return None


# ---------------------------------------------------------------- the main step

def map_account(account, targets, synonyms, approved, materiality):
    """Map one source account. Returns one row for mapping.csv plus its top
    three candidates (used by candidates.csv and the judgment step)."""
    by_id = {t["account_id"]: t for t in targets}
    key = (account["entity_id"], account["account_number"])
    candidates = score_candidates(account, targets, synonyms)[:3]
    row = {
        "entity_id": account["entity_id"],
        "account_number": account["account_number"],
        "account_name": account["account_name"],
        "source_type": account["source_type"],
        "balance": account["balance"],
        "target_id": "", "target_name": "", "confidence": 0.0,
        "method": "", "reason": "", "flags": [],
    }

    if key in approved:                                   # step 1
        target = by_id[approved[key]]
        row.update(method="approved", confidence=APPROVED_SCORE,
                   reason="Approved in an earlier period")
    elif is_suspense(account):                            # step 2
        row.update(method="suspense", reason="Suspense-style account: never mapped automatically")
        row["flags"].append("SUSPENSE")
        return row, candidates
    elif exact_match(account, targets, synonyms):         # step 3
        target = exact_match(account, targets, synonyms)
        row.update(method="exact", confidence=EXACT_SCORE,
                   reason=f"Name matches '{target['account_name']}' (directly or via the synonym list)")
    else:                                                 # step 4
        best = candidates[0]
        target = by_id[best["target_id"]]
        row.update(method="similarity", confidence=best["score"],
                   reason=f"Closest name and description among same-type accounts (similarity {best['score']:.2f})")
        if len(candidates) > 1 and best["score"] - candidates[1]["score"] < CLOSE_CALL_GAP:
            row["flags"].append("CLOSE_CALL")

    row["target_id"] = target["account_id"]
    row["target_name"] = target["account_name"]
    # Penalties for approved and exact picks (similarity scores already include them).
    if row["method"] in ("approved", "exact"):
        if not types_agree(account["source_type"], target["account_type"]):
            row["confidence"] -= TYPE_PENALTY
        if wrong_side(account["balance"], target):
            row["confidence"] -= SIGN_PENALTY
    row["confidence"] = round(row["confidence"], 2)
    add_flags(row, account, target, approved, materiality)
    return row, candidates


def add_flags(row, account, target, approved, materiality):
    """The review flags from the spec. CLOSE_CALL and SUSPENSE are set above."""
    flags = row["flags"]
    if (not types_agree(account["source_type"], target["account_type"])
            or moves_to_non_operating(account["source_type"], target)):
        flags.append("TYPE_MISMATCH")
    if wrong_side(account["balance"], target):
        flags.append("SIGN")
    if row["confidence"] < REVIEW_BELOW:
        flags.append("LOW_CONFIDENCE")
    # MATERIAL: a big balance that no person has approved, and that wasn't an
    # exact or synonym name match (those don't need a second look for size alone).
    limit = materiality.get(account["entity_id"])
    if limit is not None and abs(account["balance"]) >= limit and row["method"] not in ("approved", "exact"):
        flags.append("MATERIAL")
    # NEW_ACCOUNT: only once this entity has approved mappings (not the first period).
    entity_has_history = any(e == account["entity_id"] for e, _ in approved)
    if entity_has_history and row["method"] != "approved":
        flags.append("NEW_ACCOUNT")


def map_trial_balance(tb, targets, synonyms=None, approved=None, materiality=None):
    """Map every account in one trial balance.
    Returns (rows, candidates) where candidates is {(entity, account): top three}."""
    synonyms = load_synonyms() if synonyms is None else synonyms
    approved = load_approved() if approved is None else approved
    materiality = load_materiality() if materiality is None else materiality
    rows, candidates = [], {}
    for account in tb:
        row, cands = map_account(account, targets, synonyms, approved, materiality)
        rows.append(row)
        candidates[(account["entity_id"], account["account_number"])] = cands
    return rows, candidates


# ---------------------------------------------------------------- output files

MAPPING_COLUMNS = ["entity_id", "account_number", "account_name", "source_type", "balance",
                   "target_id", "target_name", "confidence", "method", "reason", "flags"]


def write_mapping(rows, path):
    """output/mapping.csv: one row per source account. Flags are joined with ';'."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MAPPING_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({**r, "flags": ";".join(r["flags"]), "balance": f"{r['balance']:.2f}"})


def write_candidates(rows, candidates, path):
    """output/candidates.csv: the top three targets for every mapped account,
    with the rule score of each. Claude Code reads this in the judgment step."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["entity_id", "account_number", "account_name", "source_type", "balance",
                    "rule_confidence", "rank", "target_id", "target_name", "candidate_score"])
        for r in rows:
            if r["method"] == "suspense":
                continue
            for rank, c in enumerate(candidates[(r["entity_id"], r["account_number"])], start=1):
                w.writerow([r["entity_id"], r["account_number"], r["account_name"], r["source_type"],
                            f"{r['balance']:.2f}", r["confidence"], rank, c["target_id"],
                            c["target_name"], c["score"]])


# ---------------------------------------------------------------- answer key

def accuracy(rows, answer_key_path=DATA_DIR / "answer_key.csv"):
    """(right, mappable): first picks that are in the answer key's acceptable
    targets, out of accounts that should be mapped (suspense excluded)."""
    key = {(r["entity_id"], r["account_number"]): r for r in read_csv(answer_key_path)}
    right = mappable = 0
    for r in rows:
        answer = key[(r["entity_id"], r["account_number"])]
        if not answer["expected_target"]:
            continue
        mappable += 1
        if r["target_id"] in answer["acceptable_targets"].split(";"):
            right += 1
    return right, mappable


# ---------------------------------------------------------------- run the rules

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"


def run_rules(tb_path, out_dir=OUTPUT_DIR):
    """Load one trial balance, map it with the rules, and write
    mapping.csv and candidates.csv. Returns (rows, candidates)."""
    from .data import load_target_coa, load_trial_balance
    tb = load_trial_balance(tb_path)
    rows, candidates = map_trial_balance(tb, load_target_coa())
    write_mapping(rows, Path(out_dir) / "mapping.csv")
    write_candidates(rows, candidates, Path(out_dir) / "candidates.csv")
    return rows, candidates


if __name__ == "__main__":
    # python3 -m coa_mapper.match data/source_tb_northbeam_2026-10.csv
    import sys
    rows, _ = run_rules(sys.argv[1])
    right, mappable = accuracy(rows)
    flagged = sum(1 for r in rows if r["flags"])
    print(f"Mapped {len(rows)} accounts. Rules alone: {right} of {mappable} right "
          f"on the first pick ({right / mappable:.0%}). {flagged} flagged for review.")
    print("Wrote output/mapping.csv and output/candidates.csv")
