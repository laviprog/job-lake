FROM apache/airflow:3.2.2

ARG SPARK_VERSION=4.1.2
ARG SPARK_MINOR_VERSION=4.1
ARG SCALA_BINARY_VERSION=2.13
ARG ICEBERG_VERSION=1.11.0
ARG COURSIER_VERSION=2.1.24

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        openjdk-17-jre-headless procps curl ca-certificates \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

USER airflow

RUN pip install --no-cache-dir \
      apache-airflow-providers-apache-spark \
      pyspark==${SPARK_VERSION}

RUN set -eux; \
    PYSPARK_JARS="$(python -c 'import pyspark, os; print(os.path.join(os.path.dirname(pyspark.__file__), "jars"))')"; \
    curl -fL "https://github.com/coursier/coursier/releases/download/v${COURSIER_VERSION}/coursier.jar" \
      -o /tmp/coursier.jar; \
    java -jar /tmp/coursier.jar fetch \
      "org.apache.spark:spark-sql-kafka-0-10_${SCALA_BINARY_VERSION}:${SPARK_VERSION}" \
      "org.apache.iceberg:iceberg-spark-runtime-${SPARK_MINOR_VERSION}_${SCALA_BINARY_VERSION}:${ICEBERG_VERSION}" \
      "org.apache.iceberg:iceberg-aws-bundle:${ICEBERG_VERSION}" \
      --classpath \
      | tr ':' '\n' \
      | xargs -I{} cp -v {} "${PYSPARK_JARS}/"; \
    rm -rf /home/airflow/.cache/coursier /tmp/coursier.jar \
