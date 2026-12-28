"""The common colours of Layer 2, indexes 0 to 31, for all painters and for the program."""

BLACK, SHADOW = 0, 1
TEXT = 2                        # 8 rows of a letter, from the top
GREEN = 10                      # the same for the scores
PANEL, PANEL_LIGHT, PANEL_EDGE = 18, 19, 20
BUBBLE, BUBBLE_EDGE = 21, 22
LAMP_OFF, LAMP_OFF2 = 23, 24
LAMP_RED, LAMP_RED2 = 25, 26
LAMP_WHITE, LAMP_WHITE2 = 27, 28
RED = 29
BLUE = 30
GREY = 31

# red, green and blue, 0 to 7
COMMON = [
    (0, 0, 0), (0, 0, 0),
    (7, 7, 7), (7, 7, 6), (7, 7, 5), (7, 7, 3), (7, 6, 2), (7, 5, 1), (7, 4, 0), (6, 3, 0),
    (6, 7, 6), (5, 7, 4), (4, 7, 3), (3, 7, 2), (2, 6, 1), (1, 5, 1), (0, 5, 1), (0, 4, 1),
    (1, 0, 1), (2, 0, 1), (6, 4, 1),
    (7, 7, 7), (1, 1, 2),
    (2, 1, 1), (3, 2, 1),
    (7, 1, 0), (7, 4, 3),
    (6, 6, 7), (7, 7, 7),
    (6, 0, 0), (0, 0, 5), (4, 4, 4),
]


def rgb(c):
    return tuple(v * 255 // 7 for v in c)
