import collections
import json
import math
import os
import random
import re
import string
from typing import Never, Any, Generator

history_entry = collections.namedtuple('history', ('guess', 'mask', 'contains', 'excludes'))

def has_digits(_str):
   for _l in _str:
      if _l in '0123456789':
         return True
   return False

def valid(_str:str) -> bool:
    for c in _str.upper():
        if c not in string.ascii_uppercase:
            return False
    return True

g_words:list[str] = []
g_width = 5
g_smart = random.random() < 0.69
STUMPED = 'Stumpers'

def load(wordlist:str=os.path.join('txt', 'wordlist.txt'), width=g_width):
    global g_words

    with open(wordlist) as f:
        g_words = [l.strip().upper() for l in f.readlines() if (not l.startswith('#')) and (not l[0].isupper()) and valid(l.strip()) and len(l.strip()) == width]

def combine_masks(masks:list[str]) -> str:
    """combine individual masks (green squares) into single result"""
    # sanity check that all masks are same length
    l = len(masks[0])
    for mask in masks:
        assert len(mask) == l
    combined = ['.'] * l
    for mask in masks:
        for i, char in enumerate(mask):
            if char != '.':
                # masks shouldn't collide
                assert combined[i] == '.' or combined[i] == char
                combined[i] = char
    return ''.join(combined)

def candidates(mask:str='.....', contains:str='', excludes:str='') -> Generator[str, Any, None]:
    # hard mode assumed for now
    m = re.compile(f'^{mask}$')
    for w in g_words:
        #if m.match(w) and c.search(w) and (not excludes or not e.search(w)):
        #    yield w
        #continue
        if m.match(w):
            # greens (or blanks) match, time to check for yellows (if any)
            for c in contains:
                if (mask.count(c) + contains.count(c)) > w.count(c):
                    break
            else:
                # yellows are also OK, now check for already-guessed letters
                for c in excludes:
                    if c in w:
                        break
                else:
                    yield w

def candidates2(history:list[tuple[str,str,str,str]]=None) -> Generator[str, Any, None]:

    #m = re.compile(f'^{mask}$')
    guesses = [t[0] for t in history]
    masks = [t[1] for t in history]
    conts = [t[2] for t in history]
    total_excludes = ''.join([t[3].replace('.', '') for t in history])
    for w in g_words:
        # ez: no previous guesses
        if w in guesses:
            continue

        # also ez: no banned letters
        skip = False
        for x in total_excludes:
            if x in w:
                skip = True
                break
        if skip:
            continue

        # trickier: nothing matching existing positioning rules
        for m in masks:
            if not re.match(m, w):
                skip = True
                break
        if skip:
            continue

        # uhh not that tricky tbh: no words containing letters we know are in there
        for cont in conts:
            for c in cont:
                if c != '.' and c not in w:
                    skip = True
                    break
            if skip:
                break
        if skip:
            continue

        # anything surviving this Gauntlet is possible
        yield w

def eval_to_re(evstr:str) -> str:
    return re.sub(r"[a-z]", ".")

def pick(mask:str='.....', contains:str='', excludes:str='') -> str:
    return random.choice(tuple(candidates(mask, contains, excludes)))

def pick2(history:list[tuple[str,str,str,str]]=[]) -> str:
    default = '.' * g_width
    if history:
        _, mask, contains, excls = history[-1]
        excludes = ''.join([e.replace('.', '') for (_,_,_,e) in history])
        legal = list(candidates(mask, contains.replace('.', ''), excludes))
    else:
        legal = list(candidates(mask=default))
    # for prev_guess, _, prev_contains, _ in history:
    #     # never guess the same word again
    #     if prev_guess in legal:
    #         legal.remove(prev_guess)
    #         continue
    random.shuffle(legal)
    for cand in legal:
        ok = True
        for prev_guess, _, prev_contains, prev_excls in history:
            # ensure not a repeat guess
            if prev_guess == cand:
                ok = False
                break

            # smart pick would be to avoid making the same known-wrong guesses
            if g_smart:
                # yellow-space guesses
                if prev_contains != default and re.match(prev_contains, cand):
                    ok = False
                # blank space guesses
                if prev_excls != default and re.match(prev_excls, cand):
                    ok = False

        if ok:
            return cand
    raise IndexError("whatever I give up")


def eval_guess2(secret:str, guess:str) -> tuple[str, str, str, str]:
    blank = ['.'] * g_width
    mask, contains, excludes, printout = blank[:], blank[:], blank[:], blank[:]
    secret_copy = list(secret)

    # first pass: green and black
    for i, (sc, gc) in enumerate(zip(secret, guess)):
        if sc == gc:
            # correct, green square dat sucka
            mask[i] = sc
            contains[i] = '.'
            excludes[i] = '.'
            printout[i] = '🟩'  # green
            secret_copy[i] = '.'  # remove correct letters for subsequent yellow pass
        else:
            # incorrect, could be yellow or black - default to black for now
            mask[i] = '.'
            contains[i] = '.'
            if gc not in secret:
                # this guessed character doesn't appear in secret
                excludes[i] = gc
            else:
                excludes[i] = '.'
            printout[i] = '⬛'  # black

    # second pass: yellows
    for i, gc in enumerate(guess):
        if gc in secret_copy and mask[i] == '.':
            contains[i] = gc
            excludes[i] = '.'
            printout[i] = '🟨'  # yellow
            secret_copy[secret_copy.index(gc)] = '.'  # remove left-to-right (this is my arbitrary choice, I don't know what the real game does) for subsequent guesses

    # TODO: this scheme still discards some word-level (as opposed to position-level) information
    # TODO: e.g. a secret of RIFFS and a guess of RESTS doesn't (directly) prevent
    # TODO: candidates2 from continuing to select options with 2 Ses
    # TODO: maybe the issue is in candidates2 actually
    return ''.join(mask), ''.join(contains), ''.join(excludes), ''.join(printout)


g_default_stats = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, STUMPED: 0}

def update_stats(player:str, guesses:str):
    if player not in g_state['hof']:
        g_state['hof'][player] = {str(k): v for (k,v) in g_default_stats.items()}
    if isinstance(guesses, int):
        if guesses > 6:
            guesses = STUMPED
        else:
            # even though we write default stats with keys as ints, they get loaded back as strs >:(
            guesses = str(guesses)
    g_state['hof'][player][guesses] += 1
    save_state(g_state)

def print_stats(player:str) -> str:
    if 'hof' not in g_state:
        return "No one played ever :("
    if player not in g_state['hof']:
        return f"{player} never played ever :("
    stats = g_state['hof'][player]
    total_plays = sum(stats.values())
    s = ""
    w = int(math.log10(total_plays))
    for g, t in sorted(stats.items()):
        if g != STUMPED:
            s += f"{g}/6: {t:0{w}} ({(t/total_plays)*100:.3}%)\n"
        else:
            s += f"???: {t:0{w}} ({(t/total_plays)*100:.3}%)\n"
    s += f"Tot: {total_plays}\n"
    s += f"Win: {((total_plays - stats[STUMPED])/(total_plays or 1))*100:.3}%"
    return s

def print_all_stats() -> str:
    if 'hof' not in g_state:
        return "No one played ever :("
    retval = ''
    tot_plays = tot_wins = 0
    for player in sorted(g_state['hof']):
        retval += player + ':\n\t\t'
        retval += print_stats(player).replace('\n', '\n\t\t') + '\n'
        statz = g_state['hof'][player]
        tot_plays += sum(statz.values())
        tot_wins += sum(statz.values()) - statz[STUMPED]
    retval += f"OVERALL PLAYS: {tot_plays}\n"
    retval += f"OVERALL WIN%:  {((tot_plays - tot_wins)/(tot_plays or 1))*100:.3}%"
    return retval

def autoplay() -> str:
    global g_words
    global g_smart
    g_smart = random.random() < 0.8
    load()
    #random.shuffle(g_words)
    secret = random.choice(g_words)
    # a good first guess shouldn't repeat letters
    if g_smart:
        bad = True
        while bad:
            guess = random.choice(g_words)
            for c in guess:
                if guess.count(c) != 1:
                    break
            else:
                bad = False
    else:
        guess = random.choice(g_words)
    rounds = 0
    final_str = ''
    if not g_smart:
        final_str += '{idiot}\n'
    excludes = ''
    history = []
    while rounds < 6:
        mask, cont, excl, round_str = eval_guess2(secret, guess)
        final_str += f"||`{guess}`||  {round_str}\n"
        if guess == secret:
            update_stats('Klungo', str(rounds+1))
            return final_str
        history.append((guess, mask, cont, excl))
        excludes += excl
        try:
            #guess = pick(mask, cont, excludes)
            guess = pick2(history)
        except IndexError:
            final_str += "{stumped}\n"
            update_stats('Klungo', STUMPED)
            break
        rounds += 1
    final_str += "{lament}\n" + f"||`{secret}`||"
    update_stats('Klungo', STUMPED)
    return final_str

state_fn = '.worble_state.json'

default_state = {
    'number': 0,
    'guesses': 0,
    'history': [],
    'secret': '',
    'hof': {},
}
g_state = default_state.copy()

def get_state():
    if not os.path.exists(state_fn):
        return default_state
    with open(state_fn) as state_f:
        return json.load(state_f)

def save_state(state:dict):
    with open(state_fn, 'w+') as f:
        json.dump(state, f)

def reset_state(state:dict) -> dict:
    s = state.copy()
    s['history'] = list()
    s['guesses'] = 0
    if 'number' not in s:
       s['number'] = 0
    s['secret'] = ''
    return s

def clear_persistent_state():
    save_state(default_state)

def play_round(secret, guess, state=None) -> tuple[bool|None, str, dict]:
    if not state:
        state = default_state.copy()
        state['history'] = []
        state['secret'] = secret
    if not g_words:
        global g_width
        g_width = len(secret)
        load('usr/share/dict/american-english', g_width)
    m,c,e,r = eval_guess2(secret, guess)
    state['guesses'] += 1
    rs = f"{state['guesses']} {r}"
    if guess == secret:
        state['number'] += 1
        return True, "Congratulations, {player}!", state
    elif state['guesses'] >= 6:
        state['number'] += 1
        return False, f"Sory {{player}} that sux. it was ||{secret}||", state
    else:
        state['history'].append((guess, m, c, e))
        excludes = ''.join([e.replace('.', '') for (_, _, _, e) in state['history']])
        state['total_excludes'] = excludes
        #state['options'] = list(candidates2(state['history']))
        # FIXME: candidates2 worse than below on RUPEE example in worble_test, but better than below on RIFFS example...
        all_masks = combine_masks([h[1] for h in state['history']])
        legal = list(candidates(all_masks, c.replace('.', ''), excludes))
        default = '.' * g_width
        for cand in legal[:]:
            ok = True
            for prev_guess, _, prev_contains, prev_excls in state['history']:
                # ensure not a repeat guess
                if prev_guess == cand:
                    ok = False
                    break
                # yellow-space guesses
                if prev_contains != default and re.match(prev_contains, cand):
                    ok = False
                # blank space guesses
                if prev_excls != default and re.match(prev_excls, cand):
                    ok = False
            if not ok:
                legal.remove(cand)
        state['options'] = legal[:]
        return None, rs + f"||btw: you have {len(state['options'])} options||", state

def play(player:str, line:str) -> str:
    global g_state
    global g_width
    g_state = get_state()
    retval = ''
    if m := re.search(r"\W?([A-Z)]{5,})\W?", line.upper()):
        guess = m.group(1)
    else:
        return 'what u guess ?'

    if not g_state['secret'] or g_state['guesses'] <= 0:
        secret = ''
        width = len(guess)
        load('/usr/share/dict/american-english', width)  # Vorpy will summon a meteor on me if I use my regular wordlist here. hey vorpy. this ships with linux. you can't get mad at me for this. or you shouldn't, anyway. you can still get mad if you want to. i'm not the police.
        if len(g_words) > 0:
            secret = random.choice(g_words)
        else:
            return "No words are that long (I recommend MAX 12-13 for variety's sake). anyway go 2 hell"
        g_width = width
        g_state['secret'] = secret
        if g_width > 5:
            retval += "Wow u brave... Brave Mode Enabled. brave mode turn on. we get signal...\n"
    else:
        secret = g_state['secret']
        g_width = len(secret)
        if not g_words:
            load('/usr/share/dict/american-english', g_width)

    if len(guess) < len(secret):
        return f'Current secret is {len(secret)} letters, u only guessed {len(guess)} u silly billy'

    if len(secret) > 5 and guess not in g_words:
        try:
            example = pick2(g_state['history'])
        except IndexError:
            g_width = len(secret)
            load('/usr/share/dict/american-english', len(secret))
            try:
                example = pick2()
            except IndexError:
                return f"Fuck man I don't know what's going on, yell at spacecow. The secret is ||{secret}||"
        return f"BRAVERY REQUIRES A PRICE. YOU MUST GUESS WORDS I RECOGNIZE. ||May I suggest {example}?||"

    g_state['guesses'] += 1
    try:
        mask, cont, excl, rs = eval_guess2(secret, guess)
        retval += f"{g_state['guesses']} {rs}"
        if guess == secret:
            retval += f"\nCongratulations, {player}!"
            update_stats(player, g_state['guesses'])
            g_state['number'] += 1
            g_state = reset_state(g_state)
        elif g_state['guesses'] >= 6:
            retval += f"\nSory {player} that sux. it was ||{secret}||"
            update_stats(player, STUMPED)
            g_state['number'] += 1
            g_state = reset_state(g_state)
        else:
            g_state['history'].append( (guess, mask, cont, excl) )
            excludes = ''.join([e.replace('.', '') for (_, _, _, e) in g_state['history']])
            g_state['total_excludes'] = excludes
            legal = list(candidates2(g_state['history']))
            retval += f" ||btw: you have {len(legal)} options||"
            if len(legal) > 1:
                retval += " ||might be this? ? ? " + random.choice(legal) + " idk||"
            elif len(legal) == 1:
                retval += " ||here's the answer: " + ''.join(random.sample(string.ascii_uppercase, g_width)) + " >:D||"
            else:
                retval += f" ||sorry man I thought I had this figured out... maybe I really am the dumbest klungo of all time... I didn't think anyone would find out but now here we are and I don't know what the fuck is going on. This is basically the worst day of my life.|| You have to help me by submitting a merge request to github.com/spoocecow/plankton. Anyway the secret is ||{secret}||"
        return retval
    finally:
        save_state(g_state)

persistent_best_guess_fn = ".worble_best_guess_stats.json"

def find_da_best_guess():
    #global g_cand_lens
    g_cand_lens = {}
    load('/usr/share/dict/american-english', 5)
    standings = {}
    best_word, best_score = ('', 1e10)
    if os.path.exists(persistent_best_guess_fn):
        with open(persistent_best_guess_fn) as jf:
            standings = json.load(jf)
            for g, score in standings.items():
                if score < best_score:
                    best_word, best_score = g, score

    for fake_guess in g_words:
        if fake_guess in standings:
            continue
        scores = []
        for fake_secret in g_words:
            m,c,e,r = eval_guess2(fake_secret, fake_guess)
            if (m,c,e) not in g_cand_lens:
                fake_hist = [(fake_guess, m, c, e)]
                legal = list(candidates2(fake_hist))
                score = len(legal)
                g_cand_lens[(m,c,e)] = score
            else:
                score = g_cand_lens[(m,c,e)]
            scores.append(score)
        avg_score = sum(scores)/len(scores)
        print(f"{fake_guess} averages {avg_score} candidates")
        standings[fake_guess] = avg_score
        if avg_score < best_score:
            print("   NEW BEST!")
            best_word, best_score = fake_guess, avg_score
        with open(persistent_best_guess_fn, 'w+') as jf:
            json.dump(standings, jf)