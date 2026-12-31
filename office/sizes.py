"""All sizes of the office, in centimetres. This is the only file with sizes of the building and of
the furniture. The code of a piece only holds small details, like the rounding of an edge.

Kinds of sizes, best first:
  ORDER    written on a furniture order, or told by the owner of the office
  TAPE     measured with a tape
  DESIGN   from the design drawing (in brackets on the plan)
  DRAWN    no written size, read off the lines of the plan
  ASSUMED  not on the plan at all, a usual value
When two sizes disagree, the better kind wins. See CONFLICTS at the end.
"""

# ---- heights ---------------------------------------------------------------
CEILING = 261                    # TAPE, every room
SMALL_TERRACE_DOOR_TOP = 245     # about
BIG_TERRACE_DOOR_TOP = 240       # about
WINDOW_SILL = 61                 # TAPE, both windows
WINDOW_HEIGHT = 186              # TAPE, both windows
DOOR_TOP = 210                   # ASSUMED, wall opening of every inner door and passage
RAILING_HEIGHT = 100             # ASSUMED

# ---- small office ----------------------------------------------------------
SMALL_WIDTH = 478                # TAPE
SMALL_DEPTH = 208                # TAPE
SMALL_TERRACE_DOOR = (50, 153, 5)       # TAPE, north to south: wall, door, wall

# ---- big office with kitchen -----------------------------------------------
BIG_WIDTH = 811                  # DESIGN
BIG_DEPTH = 388                  # TAPE
BIG_TERRACE_DOOR = (58, 275, 55)        # TAPE, north to south: wall, door, wall
BIG_NORTH_WALL = (317, 102, 205)        # TAPE, 317 measured twice, west to east: wall, door with frame, wall
DOOR_CLEAR = 82                  # TAPE, clear width of the door
SHORT_WALL_FROM_WEST = 482       # TAPE
SHORT_WALL = (14, 58)            # TAPE, thickness and length
VENT_BLOCK = (69, 35)            # TAPE, width and depth
KITCHEN_WALL = 280               # TAPE, from the vent block to the stub
KITCHEN_STUB = 63                # DESIGN, length of the stub

# ---- office for three ------------------------------------------------------
THREE_WIDTH = 445                # TAPE
THREE_DEPTH = 285                # TAPE
THREE_WINDOW = (43, 183, 60)     # TAPE, north to south: wall, window, wall
THREE_DOOR = 103                 # TAPE, door with frame, against the south wall

# ---- meeting room ----------------------------------------------------------
MEETING_WIDTH = 443              # TAPE
MEETING_DEPTH = 308              # TAPE
MEETING_WINDOW = (56, 182, 69)   # TAPE, north to south: wall, window, wall
TV_WALL = 198                    # TAPE, the rest of this side is the entrance without a door

# ---- bathrooms, WC, hallway, storage ---------------------------------------
BATH_WIDTH = 285                 # DESIGN, both bathrooms
BATH_1_DEPTH = 165               # DESIGN
BATH_1_SHAFT = (72, 39)          # DRAWN, width and depth
BATH_1_DOOR = (90, 80)           # DRAWN, distance from the west wall, opening
BATH_2_DOOR = (152, 80)          # DRAWN, distance from the west wall, opening
WC_WIDTH = 120                   # DESIGN
WC_DEPTH = 181                   # DESIGN, from the area of 2.2 m2
WC_DOOR = (80, 10)               # DRAWN, opening, distance from the south wall
HALLWAY_WIDTH = 110              # DESIGN
STORAGE_WIDTH = 130              # DRAWN
STORAGE_DEPTH = 85               # DESIGN, from the area of 1.1 m2
PASSAGE_DOOR = (10, 90)          # DRAWN, distance from the storage wall, opening
ENTRANCE_DOOR = (16, 100)        # DRAWN, distance from the WC wall, opening

# ---- terrace ---------------------------------------------------------------
TERRACE_DEPTH = 152              # DESIGN
TERRACE_COLUMN = (35, 42)        # DRAWN, width and length
TERRACE_COLUMN_FROM_NORTH = 321  # DRAWN
TERRACE_PIER = (20, 72)          # DRAWN, thickness and length, at the south end
RAILING = 4                      # ASSUMED, thickness

# ---- wall thickness (approximate on the plan) ------------------------------
LONG_WALL = 30                   # DRAWN, north and south
WEST_WALL = 20                   # DRAWN
EAST_WALL = 25                   # DRAWN
INNER_WALL = 12                  # DRAWN
THIN_WALL = 7                    # DRAWN, shaft in the WC
FLOOR = 20                       # ASSUMED

# ---- doors and windows -----------------------------------------------------
DOOR_FRAME = 4                   # ASSUMED, where the clear width was not measured
DOOR_LEAF = 4                    # ASSUMED
WINDOW_FRAME = 6                 # ASSUMED, visible width
WINDOW_FRAME_DEPTH = 8           # ASSUMED

# ---- glass wall between the desks and the kitchen, new -----------------------
# It continues the short wall to the wall of the small office. Its door is at that end.
GLASS_DOOR = 95                  # CHOSEN, clear width of the sliding door
GLASS_DOOR_LEAF = 100            # CHOSEN, covers the opening on both sides
GLASS_DOOR_OPEN = 0.65           # CHOSEN, how far the door stands open, 0 to 1
GLASS_FRAME = (5, 6)             # CHOSEN, visible width and depth of the black profiles
GLASS_PANES = 2                  # CHOSEN, beside the door

# ---- on the walls: radiators and air conditioners ---------------------------
# room, wall, where it starts along the wall (from the west or north end of the room), length
RADIATORS = (('big', 'north', 14, 66), ('big', 'south', 16, 80), ('small', 'south', 10, 45), ('three', 'east', 101, 85))    # DRAWN
RADIATOR = (9, 8, 58)            # depth DRAWN; lower and upper edge ASSUMED, below the window sill
AIR_CONDITIONERS = (('big', 'south', 40, 85), ('small', 'south', 20, 80), ('three', 'north', 360, 80))    # DRAWN
AIR_CONDITIONER = (22, 30, 8)    # depth DRAWN; height and distance to the ceiling ASSUMED, the plan says "near the ceiling"
KITCHEN_TILES = (80, 60)         # DRAWN, about 80 from the kitchen wall; size of one tile

# ---- areas written on the plan, m2 (only for the check) --------------------
AREAS = {'Small office': 9.9, 'Big office': 31.2, 'Office for three': 12.7, 'Meeting room': 13.6,
         'WC': 2.2, 'Bathroom 1': 4.5, 'Bathroom 2': 5.4, 'Storage': 1.1}

# ============================================================================
# FURNITURE. Sizes are (width, depth, height). COUNT is what was bought.
# ============================================================================
COUNT = {'desk 140': 5, 'desk 120': 6, 'office chair': 12, 'meeting table': 1, 'sideboard': 1,
         'meeting chair': 8, 'kitchen': 1, 'fridge': 1, 'bar table': 1, 'bar stool': 4, 'tv': 1}
SPARE_OFFICE_CHAIRS = 1          # ORDER, stays out of the rooms

DESK_WIDTHS = (140, 120)         # ORDER
DESK_TOP_DEPTH = 68              # ORDER
DESK_EXTENSION = 12              # ORDER, at the back
DESK_HEIGHT = 74                 # ASSUMED, the frame can move up and down
DESK_TOP = 2.5                   # ASSUMED, thickness
MONITOR = (61.2, 36.4)           # 27 inch: outer width and height, picture 59.8 x 33.6
MONITOR_PICTURE = (59.8, 33.6)
RISER = (108, 25, 10)            # ASSUMED
LAPTOP = (35.4, 24.2, 1.6)       # 15 inch, closed

OFFICE_CHAIR = (66, 66, 128)     # ORDER, height from 125 to 133
OFFICE_CHAIR_SEAT = 48           # ASSUMED

MEETING_TABLE = (180, 90, 77)    # ORDER, closed
MEETING_TABLE_OPEN = 220         # ORDER
MEETING_CHAIR = (45, 64, 100)    # ORDER
MEETING_CHAIR_SEAT = 48          # ASSUMED
SIDEBOARD = (178, 44, 87)        # ORDER
TV = (144.8, 5.5, 83.2)          # 65 inch: outer size, picture 143.9 x 80.9
TV_PICTURE = (143.9, 80.9)
TV_BOTTOM = 105                  # ASSUMED, above the floor

KITCHEN = (276, 60, 90)          # ORDER, the height is ASSUMED
KITCHEN_UNITS = (('oven', 60), ('dishwasher', 60), ('sink', 66), ('hob', 90))   # from the hallway end
KITCHEN_TOP = 3.8                # ASSUMED, thickness of the worktop
KITCHEN_PLINTH = 10              # ASSUMED
HOOD_WIDTH = 90                  # ORDER
HOOD_BOTTOM = 158                # ASSUMED, above the floor
FRIDGE = (91, 65, 178)           # ORDER

BAR_TABLE = (120, 70, 105)       # ORDER
BAR_STOOL = (51, 52, 96)         # ORDER
BAR_STOOL_SEAT = 70              # ASSUMED

RUBBER_PLANT = (80, 80, 165)     # ASSUMED, a small tree with big leaves
SNAKE_PLANT = (42, 42, 92)       # ASSUMED, tall stiff leaves

# ============================================================================
# PLACES. Distances between pieces of furniture. The rest is worked out in layout.py.
# ============================================================================
DESK_GAP = 5                     # ORDER, on every side between two desks, because each one moves up and down
CHAIR_FROM_DESK = 23             # CHOSEN, from the front edge of the desk to the middle of the chair

FRIDGE_FROM_SHORT_WALL = 4       # CHOSEN
BAR_TABLE_AT = (600, 167)        # CHOSEN, its middle: from the terrace wall, from the wall of the small office
BAR_STOOL_FROM_MIDDLE = 59       # CHOSEN, from the middle of the bar table to the middle of the stool
BAR_STOOL_STEP = 58              # CHOSEN, from stool to stool
DESK_FROM_WALL = 3               # CHOSEN, a desk that moves up and down must not scratch the wall
DESK_FROM_DOOR = 5               # CHOSEN, office for three: from the door frame to the desk
DESKS_FROM_WINDOW = 12           # CHOSEN, office for three: room for the radiator
SMALL_OFFICE_DESKS_AT = 225      # CHOSEN, middle of the two desks from the terrace wall
MEETING_CHAIR_SIDE = 71          # CHOSEN, from the middle line of the table to the middle of the chair
MEETING_CHAIR_END = 109          # CHOSEN, the same at the two ends of the table
MEETING_CHAIR_STEP = 58          # CHOSEN, from chair to chair

MEETING_TABLE_UP = 10            # ORDER, from the middle of the free space towards the office for three
SIDEBOARD_FROM_WINDOW_WALL = 2   # CHOSEN
PLANT_FROM_WALL = 1              # CHOSEN, from the outermost leaf

# ============================================================================
# THE LOOK
# ============================================================================
CARPET = 0.3                     # ASSUMED, thickness. Only to compare it with the oak, see real.carpet()
PLANK = (18, 200)                # CHOSEN, oak floor: width and length of a plank
SKIRTING = (1.2, 7)              # CHOSEN, boards at the foot of the walls: thickness and height
SLATS = (3, 2.4, 1.6, 1.3)       # CHOSEN, wall behind the TV: width, depth, space between two slats, board behind them
LAMP_POWER = 34                  # CHOSEN, watt in Blender, ceiling lights where there is no window
DOOR_HANDLE = 105                # ASSUMED, height
LOGO_HEIGHT = 46                 # CHOSEN, height of the sign
LOGO_AT = (241, 168)             # CHOSEN, its middle on the long outer wall: from the terrace wall, above the floor
EYE_HEIGHT = 162                 # CHOSEN, the walk through the office
WALK_SECONDS = 35                # ORDER, up to 35, with a calm look at the TV at the end

CONFLICTS = """
1. Door between the small and the big office. SETTLED: measured again, it starts 317 from the terrace
   wall in both rooms. The older 337 and 39 on the page of the small office are wrong.
2. Bathroom 2 is (174) deep on the design drawing. The TV wall behind it, 198 with a tape, gives 186,
   and the written area of 5.4 m2 needs 189. Used: 186.
3. Diagonal of the small office: 514 with a tape, but 478 x 208 gives 521. Used: right angles.
4. Terrace is (590) long on the design drawing, the rooms beside it add up to 608. Used: 608.
5. Entrance of the meeting room is 108 and the wall beside it 198, together 306, but the room is 308 deep.
   All three with a tape. Used: 308 and 198, so the entrance is 110.
"""
