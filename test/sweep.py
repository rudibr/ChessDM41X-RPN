import sys, game, collections
lvl=int(sys.argv[1]); seeds=range(int(sys.argv[2]),int(sys.argv[3]))
ends=collections.Counter(); n=0
for s in seeds:
    for side in (1,2):
        b,st,m=game.play(side,lvl,s*7+side,maxply=int(sys.argv[4]) if len(sys.argv)>4 else 80)
        ends[st['end']]+=1; n+=1
print('level',lvl,'games',n,'ends',dict(ends))
