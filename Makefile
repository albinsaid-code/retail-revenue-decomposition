.PHONY: data test notebooks dashboard clean help

help:
	@echo Makefile commands:
	@echo   make data       - Download and process data
	@echo   make test       - Run pytest
	@echo   make notebooks  - Execute all notebooks
	@echo   make dashboard  - Run Streamlit dashboard
	@echo   make clean      - Clean generated files

data:
	python src/download_data.py
	python src/data_loader.py

test:
	pytest tests/ -v

notebooks:
	python -m jupyter nbconvert --to notebook --execute notebooks/1.0_eda_sales_trends.ipynb --output 1.0_eda_sales_trends.ipynb
	python -m jupyter nbconvert --to notebook --execute notebooks/2.0_revenue_decomposition.ipynb --output 2.0_revenue_decomposition.ipynb
	python -m jupyter nbconvert --to notebook --execute notebooks/3.0_anomaly_detection.ipynb --output 3.0_anomaly_detection.ipynb
	@echo All notebooks executed successfully!

dashboard:
	streamlit run dashboard/app.py

clean:
	@echo Cleaning generated files...
	@if exist "outputs\\figures\\*.png" del /Q outputs\\figures\\*.png
	@if exist "outputs\\reports\\*.txt" del /Q outputs\\reports\\*.txt
	@if exist "outputs\\reports\\*.pdf" del /Q outputs\\reports\\*.pdf
	@echo Clean complete!
