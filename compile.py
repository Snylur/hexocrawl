names = [f'log/log_{k}.txt' for k in range(39, 68)]
l = []
for name in names:
    with open(name, 'r') as f:
        lines = f.read().split()
        for line in lines[::-1]:
            if line not in l[30:]: l.append(line)
with open('compiled.txt', 'w') as f:
    f.write('\n'.join(l[1:]))
