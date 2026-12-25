# La version de l'image doit suivre celle de @playwright/test dans package.json.
FROM mcr.microsoft.com/playwright:v1.66.1-noble
WORKDIR /lab
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY *.ts ./
CMD ["npx", "playwright", "test"]
