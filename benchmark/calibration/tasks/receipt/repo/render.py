def render(items, fee=0):
    def money(cents):
        return f"${cents / 100:.2f}"
    lines = [f"{name}: {money(cents)}" for name, cents in items]
    lines.append(f"TOTAL: {money(sum(cents for _, cents in items))}")
    return "\n".join(lines)
