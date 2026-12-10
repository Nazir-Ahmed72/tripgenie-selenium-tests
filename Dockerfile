# Test runner image: Python + Selenium + headless Chromium + matching ChromeDriver
FROM python:3.11-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends chromium chromium-driver fonts-liberation \
 && rm -rf /var/lib/apt/lists/*

ENV CHROME_BIN=/usr/bin/chromium \
    CHROMEDRIVER_PATH=/usr/bin/chromedriver \
    HOME=/tmp \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /tests
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# BASE_URL is passed at run time, e.g. -e BASE_URL=http://ci-frontend
CMD ["pytest"]
