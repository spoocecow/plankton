import worble

worble.load('/usr/share/dict/american-english')

h,p = worble.eval_guess2('HORSE', 'EARTH')
assert p == '🟨⬛🟩⬛🟨'

h,p = worble.eval_guess2('MOSSY', 'SORRY')
assert p == '🟨🟩⬛⬛🟩'

h,p = worble.eval_guess2('SORRY', 'MOSSY')
assert p == '⬛🟩🟨⬛🟩'

h,p = worble.eval_guess2('NANNY', 'NAPPY')
assert p == '🟩🟩⬛⬛🟩'

res, p, state = worble.play_round('LETUP', 'ORATE')
assert p.startswith('1 ⬛⬛⬛🟨🟨')
res, p, state = worble.play_round('LETUP', 'FEINT', state)
assert p.startswith('2 ⬛🟩⬛⬛🟨')
res, p, state = worble.play_round('LETUP', 'TELLY', state)
assert p.startswith('3 🟨🟩🟨⬛⬛')
assert 'LETUP' in state['options']


res, p, state = worble.play_round('RIFFS', 'WRONG')
res, p, state = worble.play_round('RIFFS', 'RESTS', state)
# TODO: how to properly encode that there is exactly one S? this game went on to suggest RISKS
res, p, state = worble.play_round('RIFFS', 'NADIR', state)
res, p, state = worble.play_round('RIFFS', 'GULCH', state)
# 2 options claimed, RISKS suggested here
assert 'RIFFS' in state['options']
if 'RISKS' in state['options']:
    print("TODO FIX IMPLIED LETTER COUNTS!!!")



# 11/24/26 klungo suggested 3 wrong things in a row :(
res, p, state = worble.play_round('RUPEE', 'LASER')
assert p.startswith('1 ⬛⬛⬛🟩🟨')
# klungo: 157 options, might be TOWER (can't be, R in 5 was yellow)
assert 'TOWER' not in state['options']
res, p, state = worble.play_round('RUPEE', 'BERET', state)
assert p.startswith('2 ⬛🟨🟨🟩⬛')
# klungo: 110 options, might be GORED (can't be, R in 3 was yellow, E in 2 yellow means 2 Es)
assert 'GORED' not in state['options']
res, p, state = worble.play_round('RUPEE', 'CREEK', state)
assert p.startswith('3 ⬛🟨🟨🟩⬛')
# klungo: 87 options, might be DRIED (can't be, R in 2 was yellow, E 3 yellow means 2 Es)
assert 'DRIED' not in state['options']
assert 'RUPEE' in state['options']