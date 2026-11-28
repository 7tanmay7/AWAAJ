from __future__ import annotations


def word_error_rate(reference: str, hypothesis: str) -> float:
    """Compute standard Levenshtein Word Error Rate (WER)."""
    ref = reference.lower().split()
    hyp = hypothesis.lower().split()
    if not ref:
        return 0.0 if not hyp else 1.0

    dp = [[0] * (len(hyp) + 1) for _ in range(len(ref) + 1)]
    for i in range(len(ref) + 1):
        dp[i][0] = i
    for j in range(len(hyp) + 1):
        dp[0][j] = j

    for i in range(1, len(ref) + 1):
        for j in range(1, len(hyp) + 1):
            cost = 0 if ref[i - 1] == hyp[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost,
            )
    return round(dp[len(ref)][len(hyp)] / len(ref), 4)


def retrieval_precision_recall(
    retrieved_texts: list[str],
    expected_keywords: list[str],
) -> tuple[float, float]:
    if not expected_keywords:
        return 1.0, 1.0
    if not retrieved_texts:
        return 0.0, 0.0

    hits = 0
    for kw in expected_keywords:
        kw_low = kw.lower()
        if any(kw_low in txt.lower() for txt in retrieved_texts):
            hits += 1
    recall = hits / len(expected_keywords)

    useful_chunks = 0
    for txt in retrieved_texts:
        t_low = txt.lower()
        if any(kw.lower() in t_low for kw in expected_keywords):
            useful_chunks += 1
    precision = useful_chunks / len(retrieved_texts)
    return round(precision, 4), round(recall, 4)
