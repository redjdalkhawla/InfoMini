# Image légère avec Python
FROM python:3.12-slim

WORKDIR /app

# On installe d'abord les dépendances (meilleur cache Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Puis le code du projet
COPY . .

# L'application web écoute sur toutes les interfaces du conteneur
ENV HOST=0.0.0.0 PORT=5000
EXPOSE 5000

CMD ["python", "app_web.py"]
