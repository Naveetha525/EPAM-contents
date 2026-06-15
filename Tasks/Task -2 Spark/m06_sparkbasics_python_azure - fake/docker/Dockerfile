# # Use Ubuntu as the base image for better compatibility
# FROM ubuntu:22.04

# # Define build arguments
# ARG SPARK_VERSION=3.5.0
# ARG HADOOP_VERSION=3.3.6
# ARG SPARK_UID=185
# ARG SPARK_GID=999

# # Set environment variables
# ENV SPARK_HOME=/opt/spark
# ENV HADOOP_HOME=/opt/hadoop
# ENV PATH="$SPARK_HOME/bin:$HADOOP_HOME/bin:$PATH"
# ENV PYTHONUNBUFFERED=1

# # Install system dependencies and Python 3
# RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y \
#     bash curl wget openjdk-11-jdk libstdc++6 glibc-source krb5-user libnss3 tini python3 python3-pip python3-setuptools \
#     && rm -rf /var/lib/apt/lists/*

# # Ensure Python3 is the default
# RUN ln -s /usr/bin/python3 /usr/bin/python

# # Download and install Apache Spark
# RUN wget -O /tmp/spark-${SPARK_VERSION}-bin-without-hadoop.tgz \
#     "https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-without-hadoop.tgz" && \
#     tar -xzf /tmp/spark-${SPARK_VERSION}-bin-without-hadoop.tgz -C /opt/ && \
#     ln -s /opt/spark-${SPARK_VERSION}-bin-without-hadoop ${SPARK_HOME} && \
#     rm -f /tmp/spark-${SPARK_VERSION}-bin-without-hadoop.tgz

# # Download and install Hadoop
# RUN wget -O /tmp/hadoop-${HADOOP_VERSION}.tar.gz \
#     "https://archive.apache.org/dist/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz" && \
#     tar -xzf /tmp/hadoop-${HADOOP_VERSION}.tar.gz -C /opt/ && \
#     ln -s /opt/hadoop-${HADOOP_VERSION} ${HADOOP_HOME} && \
#     rm -f /tmp/hadoop-${HADOOP_VERSION}.tar.gz

# # Set Spark classpath
# ENV SPARK_DIST_CLASSPATH="$HADOOP_HOME/etc/hadoop:$HADOOP_HOME/share/hadoop/common/lib/*:$HADOOP_HOME/share/hadoop/common/*:$HADOOP_HOME/share/hadoop/hdfs:$HADOOP_HOME/share/hadoop/hdfs/lib/*:$HADOOP_HOME/share/hadoop/hdfs/*:$HADOOP_HOME/share/hadoop/mapreduce/*:$HADOOP_HOME/share/hadoop/yarn:$HADOOP_HOME/share/hadoop/yarn/lib/*:$HADOOP_HOME/share/hadoop/yarn/*:$HADOOP_HOME/share/hadoop/tools/lib/*"

# # Install additional Python packages for Spark
# RUN pip3 install --no-cache-dir --upgrade pip setuptools wheel && \
#     pip3 install --no-cache-dir pygeohash requests opencage

# # Copy necessary files
# COPY ./entrypoint.sh /opt/
# COPY ./dist/sparkbasics-*.egg /opt/
# COPY --from=extra-source ./src /opt/src

# # Ensure scripts are executable
# RUN chmod +x /opt/*.sh

# # Ensure tini is installed and create a symlink for compatibility
# RUN ln -s /usr/bin/tini /sbin/tini

# RUN groupadd -g $SPARK_GID spark && \
#     useradd -m -u $SPARK_UID -g $SPARK_GID spark

# # Set working directory
# WORKDIR ${SPARK_HOME}/work-dir

# # Set ownership of necessary directories
# RUN mkdir -p /opt/spark/work-dir && \
#     chown -R spark:spark /opt/spark/work-dir && \
#     chmod -R 777 /opt/spark/work-dir

# RUN chown spark:spark /opt/sparkbasics-*.egg && chmod 644 /opt/sparkbasics-*.egg

# # Switch to non-root user
# USER ${SPARK_UID}

# # Set entrypoint
# ENTRYPOINT [ "/usr/bin/tini", "--", "/opt/entrypoint.sh" ]




# # Use Ubuntu as the base image for better compatibility
# FROM ubuntu:22.04

# ARG SPARK_VERSION=3.5.0
# ARG HADOOP_VERSION=3.3.6
# ARG SPARK_UID=185
# ARG SPARK_GID=999

# ENV SPARK_HOME=/opt/spark
# ENV HADOOP_HOME=/opt/hadoop
# ENV JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
# ENV PATH="$SPARK_HOME/bin:$HADOOP_HOME/bin:$PATH"

# RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y \
#     bash curl wget openjdk-11-jdk tini python3 python3-pip \
#     && rm -rf /var/lib/apt/lists/*

# RUN ln -s /usr/bin/python3 /usr/bin/python

# RUN wget -qO /tmp/spark.tgz \
#     https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-without-hadoop.tgz && \
#     tar -xzf /tmp/spark.tgz -C /opt && \
#     ln -s /opt/spark-${SPARK_VERSION}-bin-without-hadoop ${SPARK_HOME} && \
#     rm /tmp/spark.tgz

# RUN wget -qO /tmp/hadoop.tgz \
#     https://archive.apache.org/dist/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz && \
#     tar -xzf /tmp/hadoop.tgz -C /opt && \
#     ln -s /opt/hadoop-${HADOOP_VERSION} ${HADOOP_HOME} && \
#     rm /tmp/hadoop.tgz

# RUN pip3 install --no-cache-dir requests opencage pygeohash

# COPY dist/sparkbasics-*.egg /opt/
# COPY src /opt/src
# COPY docker/entrypoint.sh /opt/entrypoint.sh

# RUN chmod +x /opt/entrypoint.sh && \
#     groupadd -g ${SPARK_GID} spark && \
#     useradd -m -u ${SPARK_UID} -g ${SPARK_GID} spark && \
#     chown -R spark:spark /opt

# USER spark

# ENTRYPOINT ["/opt/entrypoint.sh"]


# small code
# FROM apache/spark:3.5.0-python3

# USER root

# RUN mkdir -p /opt/src/main/python

# COPY src/main/python /opt/src/main/python

# ENTRYPOINT ["/opt/entrypoint.sh"]


# ###############################################
# # STAGE 1 — Base OS + Java + Python
# ###############################################
# FROM ubuntu:22.04 AS base

# ARG DEBIAN_FRONTEND=noninteractive

# RUN apt-get update && \
#     apt-get install -y --no-install-recommends \
#         bash curl wget ca-certificates \
#         openjdk-11-jdk \
#         python3 python3-pip python3-setuptools python3-dev \
#         tini libnss3 krb5-user && \
#     rm -rf /var/lib/apt/lists/*

# RUN ln -sf /usr/bin/python3 /usr/bin/python

# ENV JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
# ENV PATH="${JAVA_HOME}/bin:${PATH}"

# ###############################################
# # STAGE 2 — Spark + Hadoop Layer
# ###############################################
# FROM base AS sparkhadoop

# ARG SPARK_VERSION=3.5.0
# ARG HADOOP_VERSION=3.3.6

# ENV SPARK_HOME=/opt/spark
# ENV HADOOP_HOME=/opt/hadoop

# # Spark (without Hadoop)
# RUN wget -O /tmp/spark.tgz \
#     "https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-without-hadoop.tgz" \
#     && tar -xzf /tmp/spark.tgz -C /opt/ \
#     && mv /opt/spark-${SPARK_VERSION}-bin-without-hadoop ${SPARK_HOME} \
#     && rm -f /tmp/spark.tgz

# # Hadoop
# RUN wget -O /tmp/hadoop.tgz \
#     "https://archive.apache.org/dist/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz" \
#     && tar -xzf /tmp/hadoop.tgz -C /opt/ \
#     && mv /opt/hadoop-${HADOOP_VERSION} ${HADOOP_HOME} \
#     && rm -f /tmp/hadoop.tgz

# # Baseline classpath
# ENV SPARK_DIST_CLASSPATH="$HADOOP_HOME/etc/hadoop:$HADOOP_HOME/share/hadoop/common/lib/*:$HADOOP_HOME/share/hadoop/common/*:$HADOOP_HOME/share/hadoop/hdfs:$HADOOP_HOME/share/hadoop/hdfs/lib/*:$HADOOP_HOME/share/hadoop/hdfs/*:$HADOOP_HOME/share/hadoop/mapreduce/*:$HADOOP_HOME/share/hadoop/yarn:$HADOOP_HOME/share/hadoop/yarn/lib/*:$HADOOP_HOME/share/hadoop/yarn/*:$HADOOP_HOME/share/hadoop/tools/lib/*"

# ###############################################
# # STAGE 3 — Python Libraries
# ###############################################
# FROM sparkhadoop AS pythonlibs

# RUN pip3 install --no-cache-dir --upgrade pip setuptools wheel && \
#     pip3 install --no-cache-dir \
#         pygeohash requests opencage python-dotenv cryptography

# ###############################################
# # STAGE 4 — Final Runtime Image
# ###############################################
# FROM pythonlibs AS final

# ARG SPARK_UID=185
# ARG SPARK_GID=999

# ENV SPARK_HOME=/opt/spark
# ENV HADOOP_HOME=/opt/hadoop
# ENV JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
# ENV PATH="${JAVA_HOME}/bin:${PATH}"

# WORKDIR /opt/spark/work-dir

# # Entry + your code
# COPY docker/entrypoint.sh /opt/entrypoint.sh
# RUN sed -i 's/\r$//' /opt/entrypoint.sh && chmod +x /opt/entrypoint.sh

# COPY docker/dist/ /opt/dist/
# COPY src/ /opt/src/


# # Azure ABFS connector JARs (Hadoop 3.3.6)
# ENV SPARK_JARS_DIR=/opt/spark/jars
# USER root
# RUN curl -fsSL -o ${SPARK_JARS_DIR}/hadoop-azure-3.3.6.jar \
#       https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-azure/3.3.6/hadoop-azure-3.3.6.jar \
#  && curl -fsSL -o ${SPARK_JARS_DIR}/azure-storage-8.6.6.jar \
#       https://repo1.maven.org/maven2/com/microsoft/azure/azure-storage/8.6.6/azure-storage-8.6.6.jar

# RUN chmod +x /opt/entrypoint.sh && ln -sf /usr/bin/tini /sbin/tini && \
#     groupadd -g ${SPARK_GID} spark && \
#     useradd -m -u ${SPARK_UID} -g ${SPARK_GID} spark && \
#     chown -R spark:spark /opt/spark /opt/src /opt

# USER ${SPARK_UID}

# # ENTRYPOINT ["/usr/bin/tini", "--", "/opt/entrypoint.sh"]
# ENTRYPOINT ["/opt/entrypoint.sh"]

FROM ubuntu:22.04

ARG SPARK_VERSION=3.5.6
ARG HADOOP_VERSION=3.3.4
ARG SPARK_UID=185
ARG SPARK_GID=999

ENV SPARK_HOME=/opt/spark
ENV HADOOP_HOME=/opt/hadoop
ENV PATH=$SPARK_HOME/bin:$HADOOP_HOME/bin:$PATH
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/opt/src/main/python
ENV PYSPARK_PYTHON=python3
ENV PYSPARK_DRIVER_PYTHON=python3

# System deps
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y \
    bash curl wget openjdk-11-jdk tini \
    python3 python3-pip python3-setuptools \
    && rm -rf /var/lib/apt/lists/*

RUN ln -s /usr/bin/python3 /usr/bin/python

# Spark
RUN wget -q https://archive.apache.org/dist/spark/spark-${SPARK_VERSION}/spark-${SPARK_VERSION}-bin-without-hadoop.tgz && \
    tar -xzf spark-${SPARK_VERSION}-bin-without-hadoop.tgz -C /opt && \
    ln -s /opt/spark-${SPARK_VERSION}-bin-without-hadoop /opt/spark && \
    rm spark-${SPARK_VERSION}-bin-without-hadoop.tgz

# Hadoop
RUN wget -q https://archive.apache.org/dist/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz && \
    tar -xzf hadoop-${HADOOP_VERSION}.tar.gz -C /opt && \
    ln -s /opt/hadoop-${HADOOP_VERSION} /opt/hadoop && \
    rm hadoop-${HADOOP_VERSION}.tar.gz

# Python deps
RUN pip3 install --no-cache-dir pyspark==3.5.6 cryptography requests pygeohash opencage

# User
RUN groupadd -g ${SPARK_GID} spark && \
    useradd -m -u ${SPARK_UID} -g ${SPARK_GID} spark

# Copy code
COPY docker/entrypoint.sh /opt/entrypoint.sh
COPY src /opt/src

RUN chmod +x /opt/entrypoint.sh && \
    chown -R spark:spark /opt

WORKDIR /opt
USER spark

ENTRYPOINT ["/usr/bin/tini", "-s", "--", "/opt/entrypoint.sh"]
