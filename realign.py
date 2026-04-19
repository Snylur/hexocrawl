# problem: the current results are misaligned
# fix: we have to shift each

lines = []
with open('results.txt') as f:
    results = f.readlines()[::-1]
    results = [_.split() for _ in results]
    results = {_[0]: _[1:] for _ in results}
with open('ratings.txt') as f:
    ratings = f.readlines()
    ratings = [_.split() for _ in ratings]
    ratings = {_[0]: _[1] for _ in ratings}
with open('compiled.txt') as f:
    games = f.read().split()

for pid in games[::-1]:
    if pid not in results: continue
    u1, r1, u2, r2, t = results[pid]
    lines.append([pid, u1, ratings[u1], u2, ratings[u2], t])
    ratings[u1] = r1
    ratings[u2] = r2
with open('reresults.txt', 'w') as f:
    f.write('\n'.join([' '.join(_) for _ in lines[::-1]]))
