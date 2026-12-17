FROM python:3.12-slim
WORKDIR /app
COPY lablink_core.py lablink_platform.py server.py worldwide.py i18n_strings.py catalog.py booking.py ./
RUN useradd -m appuser
USER appuser
ENV PORT=8080 PYTHONUNBUFFERED=1
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python3 -c "import urllib.request,os; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8080')+'/health')"
CMD ["python3","server.py"]
