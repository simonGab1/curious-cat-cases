import json, os
from layout_a import A
try: from layout_b import B
except ImportError: B = {}
from layout_a import z
cards = {'5': ['LIVES CHECK!', 'How many hearts have you got left?', 'scene'], '11': ['STILL ALIVE?', 'Lost all five? Gary forgives you. Keep playing!', 'scene'], '14': ['LIVES CHECK!', 'Four choices to go!', 'scene']}
outro = dict(shots=[[None, 'home', z(.5, .5, 1.0, 1.12)], ['None', 'home', z(.45, .4, 1.6)], ['Tell', 'p18_4', z(.5, .5, 1.05, 1.15)], ["He's", 'home', z(.5, .5, 1.2, 1.05)], ['look', 'beach', z(.5, .5, 1.0, 1.15)], ['MINIBAR', 'beach', z(.5, .55, 1.6, 1.9)], ['Next', 'ski', [.5, .5, 1.25, .5, .5, 1.02]], ['Bring', 'ski', z(.5, .4, 1.5)]],
             end_picture='beach', end_lines=['WHICH CHOICE GOT YOU?', 'Tell me in the comments!', 'Next: Gary goes skiing...'])
json.dump(dict(puzzles={str(k): v for k, v in {**A, **B}.items()}, cards=cards, outro=outro), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layout.json'), 'w'), indent=1)
