FROM apache/airflow:3.3.1
USER root
RUN apt-get update && apt-get install -y curl gnupg unixodbc-dev \
 && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
 && curl -fsSL https://packages.microsoft.com/config/debian/$(. /etc/os-release; echo $VERSION_ID)/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
 && apt-get update && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
 && rm -rf /var/lib/apt/lists/*
USER airflow
RUN pip install --no-cache-dir pyodbc sqlalchemy pandas phonenumbers requests