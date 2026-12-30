"""her looks, for the page suites (A-SKIN)

  FIRST   the first look's own sizes, as the skin draws it with nothing saved: her words in Petal Josefin (her field 18,
          a phone 20, her messages 17), Petal's in Inter (16 · 400)
  kept()  a look saved before the pairing that has met it and went back to the look's face: Josefin Sans, every part
          following the look, its sizes as they were drawn then (KEPT) · where a suite tests what her taps do, it starts
          here, so a step or a chip reads the same whatever the first look becomes"""

FIRST = {'desktop': {'field': 18, 'say': 16, 'her': 17}, 'phone': {'field': 20, 'say': 16, 'her': 17}}
KEPT = {'desktop': {'field': 18, 'say': 15, 'her': 15}, 'phone': {'field': 20, 'say': 16, 'her': 16}}


def look(**over) -> dict:
    """one saved look, in her account's own shape (no sizes: a look saved before they existed)"""
    return {'id': 'petal', 'name': 'Petal', 'font': 'Josefin Sans', 'normal': 300, 'bold': 700, 'pic': 32,
            'whisper': {'ink': '#ffffff', 'strength': 0.7}, 'voice': None, **over}


def kept(**over) -> dict:
    """ui.petalVibes with that one look worn, the pairing already met"""
    return {'v': 2, 'pair': 1, 'on': over.get('id', 'petal'), 'looks': [look(**over)]}


def before(**over) -> dict:
    """the same, saved before the pairing existed (no `pair` in it)"""
    return {'v': 2, 'on': over.get('id', 'petal'), 'looks': [look(**over)]}
