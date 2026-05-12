#!/bin/bash

if [ "$SPARK_MODE" == "master" ]; then
  # Start the Master process
  /opt/spark/bin/spark-class org.apache.spark.deploy.master.Master \
    --host 0.0.0.0 --port 7077 --webui-port 8080
    
elif [ "$SPARK_MODE" == "worker" ]; then
  # Start the Worker process and point it to the Master URL
  /opt/spark/bin/spark-class org.apache.spark.deploy.worker.Worker \
    --webui-port 8081 $SPARK_MASTER_URL
    
else
  echo "Error: SPARK_MODE must be set to 'master' or 'worker'"
  exit 1
fi