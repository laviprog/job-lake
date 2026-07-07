FROM spark:4.1.2-scala2.13-java17-python3-ubuntu

USER root

ARG SPARK_VERSION=4.1.2
ARG SPARK_MINOR_VERSION=4.1
ARG SCALA_BINARY_VERSION=2.13
ARG ICEBERG_VERSION=1.11.0
ARG COURSIER_VERSION=2.1.24

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends curl ca-certificates; \
    curl -fL "https://github.com/coursier/coursier/releases/download/v${COURSIER_VERSION}/coursier.jar" \
      -o /tmp/coursier.jar; \
    java -jar /tmp/coursier.jar fetch \
      "org.apache.spark:spark-sql-kafka-0-10_${SCALA_BINARY_VERSION}:${SPARK_VERSION}" \
      "org.apache.iceberg:iceberg-spark-runtime-${SPARK_MINOR_VERSION}_${SCALA_BINARY_VERSION}:${ICEBERG_VERSION}" \
      "org.apache.iceberg:iceberg-aws-bundle:${ICEBERG_VERSION}" \
      --classpath \
      | tr ':' '\n' \
      | xargs -I{} cp -v {} "${SPARK_HOME}/jars/"; \
    rm -rf /root/.cache/coursier /tmp/coursier.jar /var/lib/apt/lists/*

USER spark
