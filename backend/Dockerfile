# Build stage
FROM python:3.11-slim as builder

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Production stage
FROM python:3.11-slim

WORKDIR /app

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

# Copy Python dependencies from builder
COPY --from=builder /root/.local /home/app/.local
ENV PATH="/home/app/.local/bin:$PATH"

# Copy application code
COPY --chown=app:app . .

# Create upload directories
RUN mkdir -p uploads/homework uploads/homework_submissions uploads/avatars uploads/announcements uploads/messages

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]