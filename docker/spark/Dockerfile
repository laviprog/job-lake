FROM spark:4.1.2-scala2.13-java17-python3-ubuntu

USER root

ARG SPARK_MINOR_VERSION=4.1
ARG SCALA_BINARY_VERSION=2.13
ARG ICEBERG_VERSION=1.11.0
ARG MAVEN=https://repo1.maven.org/maven2

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends curl ca-certificates; \
    rm -rf /var/lib/apt/lists/*; \
    curl -fL -o "${SPARK_HOME}/jars/iceberg-spark-runtime-${SPARK_MINOR_VERSION}_${SCALA_BINARY_VERSION}-${ICEBERG_VERSION}.jar" \
      "${MAVEN}/org/apache/iceberg/iceberg-spark-runtime-${SPARK_MINOR_VERSION}_${SCALA_BINARY_VERSION}/${ICEBERG_VERSION}/iceberg-spark-runtime-${SPARK_MINOR_VERSION}_${SCALA_BINARY_VERSION}-${ICEBERG_VERSION}.jar"; \
    curl -fL -o "${SPARK_HOME}/jars/iceberg-aws-bundle-${ICEBERG_VERSION}.jar" \
      "${MAVEN}/org/apache/iceberg/iceberg-aws-bundle/${ICEBERG_VERSION}/iceberg-aws-bundle-${ICEBERG_VERSION}.jar"

COPY pipeline/spark/ /opt/spark-apps/
ENV PYTHONPATH=/opt/spark-apps
ENV PATH=$SPARK_HOME/bin:$PATH

USER spark