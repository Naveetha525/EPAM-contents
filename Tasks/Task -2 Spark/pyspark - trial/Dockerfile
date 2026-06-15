FROM apache/spark:3.5.1

# -------------------------------
# Install Python dependencies
# -------------------------------
USER root

COPY requirements.txt /tmp/requirements.txt

# Spark image already has python3
RUN python3 -m pip install --no-cache-dir -r /tmp/requirements.txt

# -------------------------------
# Switch back to Spark user
# -------------------------------
USER spark

# -------------------------------
# Copy project files
# -------------------------------
COPY src /opt/spark/work-dir/src
COPY data /opt/spark/work-dir/data

# -------------------------------
# Set working directory
# -------------------------------
WORKDIR /opt/spark/work-dir

# -------------------------------
# Default Spark job
# -------------------------------
CMD ["/opt/spark/bin/spark-submit", "src/hello_spark.py"]
