import os

BIT = tuple(1 << i for i in range(40))


def greedy_bound(adj, mask):
    """Size of a good independent set: min-degree greedy, then (1,2)-swaps."""
    chosen = 0
    rest = mask
    while rest:
        pick = -1
        pick_deg = 99
        scan = rest
        while scan:
            bit = scan & -scan
            v = bit.bit_length() - 1
            scan ^= bit
            deg = (adj[v] & rest).bit_count()
            if deg < pick_deg:
                pick_deg = deg
                pick = v
        chosen |= BIT[pick]
        rest &= ~(BIT[pick] | adj[pick])
    # Improve: an outside vertex with no chosen neighbour joins for free;
    # two outside vertices sharing one chosen neighbour and not adjacent
    # to each other can replace it, growing the set by one.
    while True:
        outside = mask & ~chosen
        sole = {}
        grew = False
        scan = outside
        while scan:
            bit = scan & -scan
            v = bit.bit_length() - 1
            scan ^= bit
            near = adj[v] & chosen
            if not near:
                chosen |= bit
                grew = True
            elif near & (near - 1) == 0:
                sole.setdefault(near.bit_length() - 1, []).append(v)
        if grew:
            continue
        swapped = False
        for u, vs in sole.items():
            for i in range(len(vs)):
                row = adj[vs[i]]
                for j in range(i + 1, len(vs)):
                    if not row >> vs[j] & 1:
                        chosen = (chosen & ~BIT[u]) | BIT[vs[i]] | BIT[vs[j]]
                        swapped = True
                        break
                if swapped:
                    break
            if swapped:
                break
        if not swapped:
            return chosen.bit_count()


def clique_bound_search(adj, n, mask, bound):
    """Maximum independent set size in the induced subgraph on mask.

    This is a maximum clique search on the complement graph: a greedy
    colouring of the complement bounds any clique (independent set)
    inside the coloured vertices, so branches whose colour bound cannot
    beat the incumbent are pruned.  Adjacency is kept in integer bitmasks.
    """
    comp = [0] * n
    scan = mask
    while scan:
        bit = scan & -scan
        v = bit.bit_length() - 1
        scan ^= bit
        comp[v] = mask & ~adj[v] & ~bit
    best = [bound]

    def expand(candidates, depth):
        order = []
        colours = []
        left = candidates
        colour = 0
        while left:
            colour += 1
            avail = left
            while avail:
                bit = avail & -avail
                v = bit.bit_length() - 1
                order.append(v)
                colours.append(colour)
                left ^= bit
                avail ^= bit
                avail &= ~comp[v]
        for i in range(len(order) - 1, -1, -1):
            if depth + colours[i] <= best[0]:
                return
            v = order[i]
            deeper = candidates & comp[v]
            if deeper:
                expand(deeper, depth + 1)
            elif depth + 1 > best[0]:
                best[0] = depth + 1
            candidates &= ~BIT[v]

    expand(mask, 0)
    return best[0]


def component_alpha(adj, n, mask):
    """Maximum independent set size of one connected component.

    Vertices of degree at most one are taken into the set together with
    removing their neighbour (some optimum does this).  A degree-two
    vertex whose neighbours are not adjacent is folded: its two
    neighbours merge into it, which drops the optimum by exactly one.
    What remains is solved by the colouring search above.
    """
    taken = 0
    work = adj
    while mask:
        leaf = -1
        leaf_near = 0
        fold = -1
        fold_near = 0
        scan = mask
        while scan:
            bit = scan & -scan
            v = bit.bit_length() - 1
            scan ^= bit
            near = work[v] & mask
            deg = near.bit_count()
            if deg <= 1:
                leaf = v
                leaf_near = near
                break
            if deg == 2 and fold < 0:
                a_bit = near & -near
                a = a_bit.bit_length() - 1
                c = (near ^ a_bit).bit_length() - 1
                if not work[a] >> c & 1:
                    fold = v
                    fold_near = near
        if leaf >= 0:
            taken += 1
            mask &= ~(BIT[leaf] | leaf_near)
            continue
        if fold < 0:
            break
        a_bit = fold_near & -fold_near
        a = a_bit.bit_length() - 1
        c = (fold_near ^ a_bit).bit_length() - 1
        if work is adj:
            work = adj[:]
        merged = (work[a] | work[c]) & mask & ~(BIT[a] | BIT[c] | BIT[fold])
        scan = merged
        while scan:
            bit = scan & -scan
            u = bit.bit_length() - 1
            scan ^= bit
            work[u] = (work[u] & ~(BIT[a] | BIT[c])) | BIT[fold]
        work[fold] = merged
        mask &= ~(BIT[a] | BIT[c])
        taken += 1
    if not mask:
        return taken
    return taken + clique_bound_search(work, n, mask, greedy_bound(work, mask))


def cover_size(adj, n):
    """Minimum vertex cover size: n minus a maximum independent set,
    summed over connected components."""
    rest = (1 << n) - 1
    alpha = 0
    while rest:
        seed = rest & -rest
        comp = seed
        frontier = seed
        rest ^= seed
        while frontier:
            near = 0
            scan = frontier
            while scan:
                bit = scan & -scan
                near |= adj[bit.bit_length() - 1]
                scan ^= bit
            frontier = near & rest
            comp |= frontier
            rest ^= frontier
        alpha += component_alpha(adj, n, comp)
    return n - alpha


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as handle:
        nums = list(map(int, handle.read().split()))
    answers = []
    pos = 1
    for _ in range(nums[0]):
        n = nums[pos]
        m = nums[pos + 1]
        pos += 2
        adj = [0] * n
        for _ in range(m):
            u = nums[pos]
            v = nums[pos + 1]
            pos += 2
            adj[u] |= BIT[v]
            adj[v] |= BIT[u]
        answers.append(str(cover_size(adj, n)))
    stem = name[:-3] if name.endswith(".in") else name
    with open(os.path.join(out_dir, stem + ".out"), "w") as handle:
        handle.write("\n".join(answers) + "\n")


main()
