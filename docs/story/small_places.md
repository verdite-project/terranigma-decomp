# Caravan, Quatros, tourist offices, growth of the towns

Bank D4, and the common things in bank D0.

- `quatros`: the caravan `$090` with two sellers, and the Quatros with their dancers (`$08C`, `$08E`, `$08F`, `$365`, `$378`). The dancer on `$08F` wants a massage: the hero walks against her for 400 frames and gets a tip (`$090` `FLAG_MASSAGE_TIPPED`, `$408`).
- `tourist_office`: with the camera selected the clerk takes photos of Loire, Litz, Freedom, Nirlake and Suncoast (`$220` `FLAG_LOIRE_PHOTO`-`$224` `FLAG_SUNCOAST_PHOTO`). The first photo of Suncoast in three offices raises game variable `$8A` (`$250` `FLAG_SUNCOAST_AD_LOIRE`-`$252` `FLAG_SUNCOAST_AD_NIRLAKE`).
- `towns`: `Towns_GrowthScript` runs on the world map. A town changes when its list of deeds is done and the hero comes from elsewhere.
- `props` (bank D0): things to push, levers, spears, souls, a hero who falls in through a hole, poses of the hero in scenes. `Prop_PushScript` is the one script behind every thing that can be pushed about.

## Scripts that nobody uses

Some thirty scripts in these banks are named by no actor list; their names begin with `Unused` behind the place. Among them: the Ruby of Sylvain Castle as a thing in the wall, a guard, three more Quatros, an older meeting with Meilin, a stone and an ice wall of Grecliff, and an older form of the scene with the hero's arms with texts still in German. Module `debug` holds two persons for tests: one gives experience, magic and arms or starts the flight and the ending, the other sends the hero to three places of the story.
