# Sewer of Neotokio, lab tower, airship

Modules `neotokio`, `lab_tower`, `airship` and `sun_corridor`, bank D3.

## Sewer, maps `$24E`-`$256`

1. The transceiver lies in a drawer of the police station (`$1A8` `FLAG_TRANSCEIVER_FOUND`); a girl calls for help. The door on `$3E0` opens (`$1AB` `FLAG_SEWER_ENTRY_OPEN`).
2. Two more calls (`$1A9` `FLAG_SECOND_CALL` on `$252`, `$1AA` `FLAG_THIRD_CALL` on `$24F` with the Sewer Key) allow the locked grate.
3. `$253`: a lion chases the girl past the hero (`$170` `FLAG_LION_CHASE_SEEN`). `$256`: he stands between them, and the lion is Leim (`$171` `FLAG_LEIM_RECOGNIZED`). The girl gives a Starstone (`$172` `FLAG_STARSTONE_FROM_GIRL`).

## Lab tower, maps `$258`-`$270`

Meihou, Meilin, Perel, Fyda and Royd go in by several doors (`$173` `FLAG_LAB_TOWER_BEGUN`, `$174` `FLAG_MEILIN_WENT_IN`).

- Meilin: camera (`$175` `FLAG_MEILIN_PAST_CAMERA`), a circle of mirage that hides the hero from the robots (`$176` `FLAG_ROBOT_MIRAGE`).
- Perel: the crane that carries the hero was his doing (`$177` `FLAG_CRANE_JOKE`); he breaks the laser (`$192` `FLAG_LASER_BROKEN`).
- Fyda: two levers (`$193` `FLAG_FYDA_AT_LEVER`, `$2A6` `FLAG_TWO_LEVERS_DONE`). Royd: his guns open a wall (`$2A7` `FLAG_ROYD_SHOT_WALL`).
- All four press the switches at once (`$2A8` `FLAG_SHUTTERS_OPEN`).

## Airship, maps `$28B`-`$296`

1. The deck (`$194` `FLAG_AIRSHIP_BOARDED`); gun turrets shoot on it.
2. First room `$292`: Fyda gives seven bombs, Royd shows how (`$187` `FLAG_BOMBS_RECEIVED`). Places: `$292`, `$293`, twice `$294`, twice `$28E`, `$28D` (`$188` `FLAG_BOMB_1_SET` to `$18E` `FLAG_BOMB_7_SET`). Royd (`$190` `FLAG_ROYD_AT_BOMB_2`) and Fyda (`$191` `FLAG_FYDA_AT_BOMB_3`) help on the way.
3. With all seven set, Fyda lights them on `$296` and Beruga answers (`$195` `FLAG_BOMBS_LIT`). The way back is closed.
4. Stern `$28C`: Beruga falls into the propeller (`$196` `FLAG_BERUGA_DEAD`). A gull takes the hero to `$209`.

## The corridor in the sun, map `$282`

Endless violet stairs under rising lights. A voice speaks six texts while the hero walks; then `$280`.
