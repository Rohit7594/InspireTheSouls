# Inspire The Souls · Crystal Finder

The Finder is a Flask app maintained separately from the storefront. It offers a symbolic jewellery guide based on the visitor’s preferences. It makes no medical or financial predictions.

## Local development

Use Python 3.11 or newer. Create and activate a virtual environment, then run the following commands from the repository root.

```sh
python -m pip install -r requirements.txt
python -B -m unittest -v
python -B -m flask --app app run --port 8193
```

Open [the local Finder](http://127.0.0.1:8193/). For deployment use the Gunicorn command in the Procfile. Set SHOP_URL to change the shop destination, which defaults to https://inspirethesouls.com/. Storefront links point to the hosted Finder at https://inspirethesouls.onrender.com/.

## How the reading is made

1. The selected intention limits the shortlist to three stones in data/intention_crystals.json. The key Health appears as Calm, and Wealth appears as Abundance to preserve existing form submissions.
2. Choosing a specific focus puts the corresponding stone first. Leaving the focus open lets the birth reading determine the order, with the editorial order as a tiebreaker.
3. A birthday adds a fixed Western sun-sign lookup, the reduced day of the month (root), the reduced sum of the date digits (destiny), and a combined root/destiny lookup. The calendar is approximate near sign changes.
4. Reduction keeps 11, 22 and 33 at any step. The standalone associations for these numbers come from the matching double-number rows in the original personality mapping. Only crystal lists are read from that file.
5. Each distinct birth list contributes one point per included stone. Identical lists are merged. The highest-ranked stone outside the shortlist is shown separately, with profile lookup order breaking ties.
6. First names only affect the greeting. Shop inventory has no effect on ranking. To link a bracelet, set the relative product path on its stone in data/crystal_details.json. Restart the app after editing the data.

## Privacy and testing

The form submits to Flask by POST. The name and birth date are optional. The app uses them to render the response and does not write them to a database, cookies or application logs. HTML responses specify no-store. The browser stores the theme choice locally. Keep request body logging off in hosting tools.

For a manual check, choose Abundance with 8 January 2000 and leave the focus open. Pyrite should appear first. Change the focus to “Taking a new opportunity” and Green Aventurine should take first place. Change the intention, verify the old focus clears, then try a reading without personal details.
