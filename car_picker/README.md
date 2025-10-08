# Car Picker Quiz

Gradio-based quiz that shows a random car image from the scraped dataset described in [predicting-car-price-from-scraped-data/picture-scraper](https://github.com/nicolas-gervais/predicting-car-price-from-scraped-data/tree/master/picture-scraper). Each round displays a photo and up to ten make/model/year options - pick the correct one to score points.

## Prerequisites

1. **Python 3.12+** - install from [python.org](https://www.python.org/downloads/) or run `winget install Python.Python.3.12`.
2. Install dependencies once:
   ```bash
   python -m pip install -r requirements.txt
   ```

## Prepare the dataset

1. Download the image archive from the GitHub project above (or your own copy of the same data).
2. Extract the archive locally and copy the resulting `archive/` folder (the one that contains files such as `Acura_ILX_2013_....jpg`) into `car_picker/data/`.
   - Final structure example: `car_picker/data/archive/Ford_Focus_2017_...jpg`
3. You can delete `car_picker/data/.gitkeep` once images are in place; it only keeps the folder under version control.

> The helper script `setup_dataset.py` is still available in case you want to experiment with the Stanford Cars dataset from Kaggle instead, but it is not required for the scraped dataset.

## Run the web app

```bash
python app.py
```

Gradio will print a local URL (e.g. `http://127.0.0.1:7860`) that you can open in a browser.

## How the game works

- A random car image is displayed together with up to 10 make/model/year labels sampled from the dataset.
- Submitting the correct answer increases your score and immediately loads a new round.
- Use the **Restart game** button to reset the score and start fresh.
