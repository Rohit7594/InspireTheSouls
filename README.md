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
2. Choosing a specific focus puts the corresponding stone first. Leaving the focus open lets the birth reading determine the order. With no birth date, the guide uses its editorial order and omits the personality reading.
3. A birthday adds a fixed Western sun-sign lookup, the reduced day of the month (root), the reduced sum of the date digits (destiny), and a combined root/destiny lookup. The calendar is approximate near sign changes.
4. Reduction keeps 11, 22 and 33 at any step. The standalone associations for these numbers come from the matching double-number rows in the original personality mapping. The same file supplies the personality text for each ordered pair. A calendar day can produce 1 through 9, 11 or 22 as a root. Destiny can also be 33. This gives 132 reachable pairings out of 144 entries.
5. Each distinct birth list contributes one point per included stone. Identical lists are merged. For equal counts, including zero, the by_destiny table favours the stone associated with the destiny theme for that intention. Any remaining ties follow the original order. The highest-ranked stone outside the shortlist is shown separately, with profile lookup order breaking ties.
6. First names only affect the greeting. Shop inventory has no effect on ranking. To link a bracelet, set the relative product path on its stone in data/crystal_details.json. Restart the app after editing the data.

The personality text depends only on the ordered root and destiny numbers. The reflection question combines the root number with the chosen intention. These texts and the theme associations are editorial interpretations for reflection. Tests check calendar arithmetic, data coverage and ranking consistency. They cannot establish psychological accuracy.

## Privacy and testing

A successful POST returns a 303 redirect to a GET at a random reading URL. Back and refresh can reload this page without repeating the POST. Answers, including any optional name and birthday, are encrypted in a separate HttpOnly cookie scoped to each reading path for one hour. The URL contains no answers. Missing, expired or invalid cookies return the visitor to the form. HTML responses specify no-store. Only the theme preference goes into local storage. Keep request body and cookie logging off in hosting tools.

For multiple instances or to preserve readings through restarts, configure the same private FINDER_KEY environment variable on each instance. Generate it once with the command below and keep it out of source control.

```sh
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Without FINDER_KEY, the app creates a temporary key at startup. The Procfile preloads the app so workers under one Gunicorn master share it. Restarting that master invalidates existing readings.

For a navigation check, submit a reading, open a matching bracelet, use Back, and reload. Both actions should return the original result via GET. Repeat with another reading in a second tab.

For a manual check, choose Abundance with 8 January 2000 and leave the focus open. Pyrite should appear first. Change the focus to “Taking a new opportunity” and Green Aventurine should take first place. Change the intention, verify the old focus clears, then try a reading without personal details.
