"""Build a reproducible development dataset; no model calls are made here."""

import argparse
import ast
import hashlib
import json
import random
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source" / "gsm8k_test.jsonl"
SOURCE_SHA256 = "3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14"
SEED = 437109
PER_LEVEL = 30
LEVELS = ("Simple", "Intermediate", "Complex")
SBOX = (12, 5, 6, 11, 9, 0, 10, 13, 3, 14, 15, 8, 4, 7, 1, 2)


def level(steps):
    """Map the project's provisional step counts to three difficulty bands."""
    return "Simple" if steps <= 2 else "Intermediate" if steps <= 5 else "Complex"


def arithmetic(expression):
    """Evaluate a restricted annotated expression exactly; count binary operations."""
    expression = expression.replace(",", "").strip()
    tree = ast.parse(expression, mode="eval")

    def walk(node):
        # Interpret only arithmetic syntax, using fractions to avoid rounding errors.
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            raw = ast.get_source_segment(expression, node)
            if not raw or not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)", raw):
                raise ValueError("unsupported number")
            return Fraction(raw), 0
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            value, count = walk(node.operand)
            return (-value if isinstance(node.op, ast.USub) else value), count
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            a, ac = walk(node.left)
            b, bc = walk(node.right)
            if isinstance(node.op, ast.Add):
                value = a + b
            elif isinstance(node.op, ast.Sub):
                value = a - b
            elif isinstance(node.op, ast.Mult):
                value = a * b
            else:
                value = a / b
            return value, ac + bc + 1
        raise ValueError("unsupported expression")

    return walk(tree.body)


def gsm_record(item, source_line):
    """Return a candidate only if every annotated calculation is exactly consistent."""
    answer = item["answer"]
    final_match = re.search(r"####\s*(-?[\d,]+(?:\.\d+)?)\s*$", answer)
    annotations = re.findall(r"<<([^<>]+)>>", answer)
    if not final_match or not annotations:
        return None
    final = final_match.group(1).replace(",", "")
    steps = 0
    last = None
    for annotation in annotations:
        if annotation.count("=") != 1:
            return None
        left, right = annotation.split("=")
        try:
            value, count = arithmetic(left)
            reference, other_count = arithmetic(right)
        except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
            return None
        if count < 1 or other_count != 0 or value != reference:
            return None
        steps += count
        last = value
    # Consistent annotated arithmetic does not replace human review of the question.
    if steps < 1 or last != Fraction(final):
        return None
    return {
        "question_id": f"gsm8k-test-{source_line:04d}", "dataset": "GSM8K",
        "question": item["question"], "verified_answer": final,
        "reasoning_step_count": steps, "complexity_level": level(steps),
        "review_status": "pending_human_review", "source_line": source_line,
        "step_count_basis": "binary operations in marked reference calculations",
    }


def gsm_candidates(path=SOURCE):
    """Verify the pinned source and group eligible GSM8K items by difficulty."""
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("GSM8K source hash differs from the pinned source")
    groups = {name: [] for name in LEVELS}
    for line_number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        candidate = gsm_record(json.loads(line), line_number)
        if candidate:
            groups[candidate["complexity_level"]].append(candidate)
    return groups


def select_gsm(groups):
    """Select a fixed number per level using seeded, deterministic hashes."""
    selected = []
    for name in LEVELS:
        # Sorting a seeded hash makes selection independent of source iteration order.
        ordered = sorted(groups[name], key=lambda r: hashlib.sha256(
            f"{SEED}:{r['question_id']}".encode()).hexdigest())
        if len(ordered) < PER_LEVEL:
            raise ValueError(f"only {len(ordered)} eligible GSM8K {name} candidates")
        selected.extend(ordered[:PER_LEVEL])
    return selected


def toy_answer(iv, blocks):
    """Calculate the final toy-CBC block and retain its intermediate trace."""
    previous = iv
    trace = []
    for block in blocks:
        # In CBC, each plaintext block is XORed with the preceding ciphertext.
        mixed = block ^ previous
        previous = SBOX[mixed]
        trace.append({"plaintext": block, "xor_result": mixed, "ciphertext": previous})
    return previous, trace


def crypto_records():
    """Generate reproducible toy-CBC questions and their reference traces."""
    rng = random.Random(SEED)
    output = []
    mapping = ", ".join(f"{i:X}->{value:X}" for i, value in enumerate(SBOX))
    for block_count in (1, 2, 3):
        used = set()
        while len(used) < PER_LEVEL:
            iv = rng.randrange(16)
            blocks = tuple(rng.randrange(16) for _ in range(block_count))
            if (iv, blocks) in used:
                continue
            used.add((iv, blocks))
            answer, trace = toy_answer(iv, blocks)
            number = len(used)
            block_text = ", ".join(f"{b:X}" for b in blocks)
            question = (
                "A toy 4-bit CBC cipher uses the following keyed substitution table S: "
                f"{mapping}. All values are single hexadecimal digits. "
                "XOR means bitwise XOR on four bits. Starting with C0 = IV, compute "
                "each ciphertext block in order using Ci = S(Pi XOR C(i-1)). "
                f"IV = {iv:X}; plaintext blocks P1 onward = {block_text}. "
                "What is the final ciphertext block? Give one uppercase hexadecimal digit."
            )
            output.append({
                "question_id": f"crypto-cbc-{block_count}-{number:03d}",
                "dataset": "Cryptography", "question": question,
                "verified_answer": f"{answer:X}",
                "reasoning_step_count": 2 * block_count,
                "complexity_level": level(2 * block_count),
                "review_status": "pending_human_review",
                "step_count_basis": "XOR and substitution lookup per prescribed block",
                "reference_trace": trace, "iv": iv, "plaintext_blocks": list(blocks),
            })
    return output


def serialized(records):
    """Encode records consistently for reproducible dataset hashes."""
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in records).encode("utf-8")


def build():
    """Build the two datasets and a manifest with provenance and hashes."""
    candidates = gsm_candidates()
    math = select_gsm(candidates)
    crypto = crypto_records()
    files = {"gsm8k_development.jsonl": serialized(math),
             "crypto_development.jsonl": serialized(crypto)}
    manifest = {
        "dataset_version": "development-0.1", "seed": SEED,
        "source_url": "https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/test.jsonl",
        "source_sha256": SOURCE_SHA256, "per_dataset_per_level": PER_LEVEL,
        "gsm8k_eligible_counts": {k: len(v) for k, v in candidates.items()},
        "human_review": "pending; development data only",
        "files": {name: {"sha256": hashlib.sha256(content).hexdigest(),
                         "records": len(content.splitlines())} for name, content in files.items()},
    }
    files["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    return files


def main():
    """Check generated files or write them with overwrite protection."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "prepared")
    parser.add_argument("--check", action="store_true", help="compare files without writing")
    parser.add_argument("--force", action="store_true", help="replace generated files")
    args = parser.parse_args()
    files = build()
    if args.check:
        differences = [name for name, content in files.items()
                       if not (args.output_dir / name).is_file() or (args.output_dir / name).read_bytes() != content]
        if differences:
            parser.exit(1, f"Missing or different: {', '.join(differences)}\n")
        print("All generated dataset files match.")
        return
    existing = [name for name in files if (args.output_dir / name).exists()]
    if existing and not args.force:
        parser.error("generated files already exist; use --check or --force")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (args.output_dir / name).write_bytes(content)
    counts = Counter(r["complexity_level"] for r in crypto_records())
    print(f"Wrote 90 GSM8K and 90 toy cryptography development records to {args.output_dir}; crypto: {dict(counts)}")


if __name__ == "__main__":
    main()
