# Beruga's lab

Module `berugas_lab`, bank D1. Maps `$226` lift, `$227`-`$231`; the hall with the capsule is `$230`, the hall of tanks `$22F`.

1. `$227`, `$228` are dark. The switch in the north-west of `$228` brings light and opens the shutters (`$15A` `FLAG_LAB_LIGHT_ON`); the one in the south brings power (`$15B` `FLAG_LAB_POWER_ON`).
2. The lift has four stops, kept in game variable 6: `$227`, `$229`, `$22E`, `$231`. It needs `$15B` `FLAG_LAB_POWER_ON`; from stop 1 upwards also `$181` `FLAG_LAB_LIFT_TO_2` (switch between two statues on `$22D`), and to the last `$182` `FLAG_LAB_LIFT_TO_3`.
3. `$182` `FLAG_LAB_LIFT_TO_3` comes from the computer on `$22E`. It asks for a password. Yomi explains the machine (`$1AD` `FLAG_LAB_COMPUTER_EXPLAINED`); then the hero can enter it (`$1AE` `FLAG_LAB_PASSWORD_GIVEN`), and read six entries.
4. Belts on `$22B` and `$22E` carry the hero (table `BerugasLab_BeltZones`).
5. `$230`: the capsule lights up (`$15C` `FLAG_LAB_CAPSULE_SEEN`), Beruga steps out and thanks him (`$164` `FLAG_BERUGA_AWAKE`).
6. `$22F`: Beruga between the tanks. The hero has to look at the zombie in the tank and come back; then the trap closes, Beruga goes (`$167` `FLAG_BERUGA_MET`), and the hero falls: `$3D8`.
