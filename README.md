# PrintPriceAutomation

Web app and automation pipeline to parse product price sheets (.xls / .xlsx) and generate printable PDF labels.

### Stack

```
Frontend: React, TypeScript, Tailwind CSS

Backend: Python, Flask, Flask-CORS

Data & PDF: pandas, xlrd, openpyxl, reportlab
```

### Project Structure
```
├── api/
│   └── server.py
├── excelFiles/
│   └── excelFileManager.py
├── utils/
│   └── formater.py
├── printer/
│   └── printManager.py
├── files/
├── App.tsx
├── main.py
└── requirements.txt
```

### Setup
Backend
```
pip install -r requirements.txt


Frontend

npm install


Run

Start the Flask API from the project root:

python -m api.server


Start the frontend dev server in a separate terminal:

npm run dev
```

### Usage

Open the local web app in your browser.

Drop or select an .xls or .xlsx spreadsheet.

Click Generate PDF to process the product blocks and format prices.

Preview, download, or open the generated PDF in a new tab to print.
