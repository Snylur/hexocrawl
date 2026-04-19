
with open('reresults.txt') as f:
    results = f.readlines()
    results = [_.split() for _ in results]
    results = {_[0]: _[1:] for _ in results}
with open('compiled.txt') as f:
    games = f.read().split()
with open('profiles.txt') as f:
    users = f.readlines()
    users = [_.split() for _ in users]
    users = {_[0]: _[1] for _ in users}
    userlist = list(users)
with open('ratings.txt') as f:
    ratings = f.readlines()
    ratings = [_.split() for _ in ratings]
    ratings = {_[0]: _[1] for _ in ratings}

graph = [[users[_] for _ in userlist], ['1000'] * len(userlist)]

data = [results[game] for game in games if game in results]
last = 0
for a, b, c, d, t in data:
    chunk =  int(t) // 3000000
    if chunk != last:
        graph.append([*graph[-1]])
        last = chunk
    graph[-1][userlist.index(a)] = b
    graph[-1][userlist.index(c)] = d
# graph.append([ratings[i] for i in userlist])

graph = list(zip(*graph))
with open('export_cut.csv', 'w') as f:
    f.write('\n'.join([','.join(line) for line in graph]))
