def moving_average(xs, k):
    """길이 k 윈도우의 이동평균 리스트를 반환한다. len(xs) < k 이면 []."""
    out = []
    for i in range(len(xs) - k):
        out.append(sum(xs[i:i + k]) / k)
    return out


def top_k_words(text, k):
    """영문 소문자 단어(대소문자 무시) 빈도 상위 k개를 [(word, count), ...] 로 반환.
    빈도 내림차순, 빈도가 같으면 단어 사전순."""
    import re
    words = re.findall(r"[a-z]+", text)
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return sorted(counts.items(), key=lambda x: x[1], reverse=True)[:k]


def is_balanced(s):
    """(), [], {} 괄호가 올바르게 짝지어졌는지 True/False 로 반환."""
    st = []
    pairs = {")": "(", "]": "[", "}": "{"}
    for c in s:
        if c in "([{":
            st.append(c)
        elif c in pairs:
            if st.pop() != pairs[c]:
                return False
    return True
