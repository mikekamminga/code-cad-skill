---
description: Design a two-part case round a small circuit board with a plug opening
runs: 1
max_turns: 80
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill]
tags: [design]
---
I need a small case for a sensor board. From the shop listing: the board is 45 by 25 mm and 1.6 mm thick, with four 2.2 mm holes 2.5 mm in from each corner, a USB-C socket in the middle of one short edge, and nothing taller than 6 mm on top. I have not measured it yet. The case is a base and a lid, opened now and then to change a jumper, so no glue. I have M2 and M3 screws and heat-set inserts. PETG, 0.4 mm nozzle, 0.2 mm layers, printed without support.

Work in this folder. FreeCAD's command line (`freecadcmd`) is installed. Give me files I can print (STL, one per part) and tell me: how each part lies on the bed, how the plug gets to the socket, the order of assembly and which tool, what you checked and how, and what I should measure before I print. I cannot answer questions; where you would ask, choose and say what you chose.
