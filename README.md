# up-hash1

hashFiles with 0..n patterns (cases K029-K046 of up-fn1 without case()).

- K029: `hashFiles('nomatch-*')`
- K030: `hashFiles('a.txt')`
- K031: `hashFiles('a.txt', 'b.txt')`
- K032: `hashFiles('a.txt', 'b.txt', 'c.txt', 'd.txt', 'e.txt')`
- K033: `hashFiles('*.txt', '!b.txt')`
- K034: `hashFiles('b.txt', 'a.txt')`
- K035: `hashFiles('a.txt', 'a.txt')`
- K036: `hashFiles('*.txt')`
- K037: `hashFiles('**/*.txt')`
- K038: `hashFiles('A.TXT')`
- K039: `hashFiles('nomatch', 'a.txt')`
- K040: `hashFiles('')`
- K041: `hashFiles('a.txt', '')`
- K042: `hashFiles('!a.txt')`
- K043: `hashFiles(format('{0}/a.txt', github.workspace))`
- K044: `hashFiles('./a.txt')`
- K045: `hashFiles('sub/../a.txt')`
- K046: `hashFiles('/a.txt')`
