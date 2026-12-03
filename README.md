# Jingle Pace Adventskalender 🎄

![Thumbnail](thumbnail.png)

Strava Claus verteilt 24 Markdown-Türchen (`1.md`–`24.md`) mit zufälligen Laufkilometern, verteilten Ruhetagen und Sprüchen, ohne dass du im Dezember direkt einen Ultramarathon abreißen musst.

> Jingle Pace, Jingle Pace,  
> Steady all the way!  
> Oh, what fun it is to run  
> A marathon today, hey!  
> Jingle Pace, Jingle Pace,  
> Find your rhythm, stay!  
> Oh, what fun it is to run  
> And earn that medal, hey!

## Nutzung

```bash
python3 adventskalender.py # 100 km, 6 Ruhetage
python3 adventskalender.py -k 80 -r 8 # eigene km & Ruhetage
python3 adventskalender.py -d # alle Türchen löschen
```

| Flag | Default | Was es tut |
| :--- | :--- | :--- |
| `-k` / `--kilometer` | `100` | Gesamtkilometer auf 24 Tage verteilen |
| `-r` / `--ruhetage` | `6` | Ruhetage (`0`–`23`), möglichst ohne Doppel-Ruhetage |
| `-d` / `--delete` | `false` | `1.md` bis `24.md` wegräumen |
| `--ui` | `false` | Lootbox-UI auf `http://localhost:3000` im Standardbrowser öffnen |
| `--day` | aktueller Dezember-Tag | Türchen `1`–`24` statt des heutigen Tags anzeigen (nur mit `--ui`) |
