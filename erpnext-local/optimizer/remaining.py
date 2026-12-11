"""Single-vehicle insertion search from the live fix back to the approved depot."""


def optimize_remaining(data, seconds):
    stops = data['stops']
    original = list(range(1, len(stops) + 1))

    def evaluate(sequence):
        load = data['onboard']
        taken = set(data['picked'])
        previous = clock = driving = late_count = late_seconds = 0
        rows = []
        for node in sequence:
            s = stops[node - 1]
            travel = seconds[previous][node]
            clock = max(clock + travel, s['earliest'])
            late = max(0, clock - s['latest'])
            late_count += int(late > 0)
            late_seconds += late
            if s['kind'] == 'Pickup':
                taken.add(s['order'])
                load += s['weight']
            else:
                if s['order'] not in taken:
                    return None
                taken.remove(s['order'])
                load -= s['weight']
            if not 0 <= load <= data['capacity']:
                return None
            rows.append(dict(id=s['id'], arrival=clock, load=load))
            clock += s['service']
            driving += travel
            previous = node
        back = seconds[previous][-1]
        return (late_count, late_seconds, driving + back), rows, clock + back

    best = evaluate(original)
    if best is None:
        raise ValueError('Tải thực tế hoặc thứ tự lấy giao không khớp với tuyến hiện tại.')
    baseline = best[0]
    sequence = original
    while True:
        next_sequence = sequence
        for index, node in enumerate(sequence):
            rest = sequence[:index] + sequence[index + 1:]
            for dest in range(len(sequence)):
                candidate = rest[:dest] + [node] + rest[dest:]
                result = evaluate(candidate)
                if result and result[0] < best[0]:
                    best, next_sequence = result, candidate
        if next_sequence == sequence:
            break
        sequence = next_sequence
    return dict(sequence=sequence, stops=best[1], end=best[2], before=baseline, after=best[0])
