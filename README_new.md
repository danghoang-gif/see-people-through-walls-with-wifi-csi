# Image Lookup Web App

This project provides a simple web app that lets users upload images, recognize the object inside them, and look up related information on the web.

## Features

- Upload one or multiple images
- Use camera input from a browser
- Recognize the main object in each image
- Search the web for more information

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy to Streamlit Cloud

1. Push this repository to GitHub.
2. Open Streamlit Cloud and create a new app.
3. Select the repository and set the main file to `app.py`.
4. Deploy.

## Notes

- The app uses an online Hugging Face image model, so it needs internet access.
- If the recognition service fails, you can still enter a label manually to search.
