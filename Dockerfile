FROM python:3.11-slim

WORKDIR /app


COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt


COPY consolidated_tracker.py .
COPY README.md .


RUN pip install gunicorn


RUN echo '#!/bin/bash\n\
# Start a simple HTTP server in background\n\
python -m http.server $PORT --directory /app & \n\
# Run the tracker\n\
python consolidated_tracker.py' > /app/start.sh && chmod +x /app/start.sh


EXPOSE 10000


CMD ["/app/start.sh"]