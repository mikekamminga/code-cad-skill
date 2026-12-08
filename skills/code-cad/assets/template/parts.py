"""Sizes of the bought parts. One profile per part you could fit.

Every number says where it comes from: measured(), datasheet(), listing(),
assumed(). The build lists what is not yet measured; measure those before
printing anything that depends on them.

To fit another part, add a profile and pick it:  BOARD=my_other_board freecadcmd build.py
"""

from cadkit.params import measured, datasheet, standard, listing, assumed

BOARDS = {
    "demo_board": dict(
        label="Demo board 50 x 30 mm, four M2.5 holes, USB-C on one short edge",
        l=listing(50.0), w=listing(30.0),
        t=standard(1.6, "usual board thickness; measure"),
        hole_inset=assumed(3.0, "hole centre from each edge"),
        hole_d=assumed(2.7),
        top_h=assumed(8.0, "tallest part above the board"),
        usb_w=datasheet(8.94, "USB-C receptacle shell width"),
        usb_h=datasheet(3.26, "USB-C receptacle shell height"),
        usb_over=assumed(1.0, "socket sticks out past the board edge"),
        plug_w=assumed(13.0, "room a cable's plug housing needs"),
        plug_h=assumed(7.5),
    ),
}

TABLES = dict(BOARD=BOARDS)
CHOICES = dict(BOARD="demo_board")
