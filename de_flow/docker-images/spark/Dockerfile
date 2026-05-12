
# image as defined in
# https://github.com/cloudactuary/basic_docker_spark/blob/master/base/Dockerfile.base
FROM spark-base

RUN export PY4J_ZIP=$(ls ${SPARK_HOME}/python/lib/py4j-*-src.zip) && \
    echo "export PYTHONPATH=\$SPARK_HOME/python:\$PY4J_ZIP:\$PYTHONPATH" >> /etc/environment
# ENV PYTHONPATH=$SPARK_HOME/python:$SPARK_HOME/python/lib/py4j-0.10.9.9-src.zip:$PYTHONPATH

RUN --mount=type=bind,source=./src,target=/mnt/spark_files \
    cp /mnt/spark_files/entrypoint.sh ${SPARK_HOME} \
    && chmod +x ${SPARK_HOME}/entrypoint.sh

RUN adduser --disabled-password --gecos "" sparkuser \
    && chown -R sparkuser:sparkuser ${SPARK_HOME}

USER sparkuser

ENTRYPOINT ["/bin/bash", "/opt/spark/entrypoint.sh"]
