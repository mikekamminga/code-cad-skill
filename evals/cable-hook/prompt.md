---
description: Design a loaded wall hook for printing and say what was checked
runs: 1
max_turns: 80
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill]
tags: [design]
---
I need a wall hook for a coiled extension cable. The coil weighs about 3 kg. The hook must hold a coil 40 mm thick, so the opening is 40 mm, and it should stick out no more than 70 mm from the wall. Two 4 mm countersunk wood screws hold it to the wall. PETG, 0.4 mm nozzle, a printer with a 256 mm bed. I print without support.

Work in this folder. FreeCAD's command line (`freecadcmd`) is installed. Give me a file I can print (STL) and tell me: which face goes on the bed and why, how you know it prints without support, how you know it carries the load, and what you did not check. I cannot answer questions; where you would ask, choose and say what you chose.
