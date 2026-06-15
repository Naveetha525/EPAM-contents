# #!/bin/bash
# set -euxo pipefail

# myuid=$(id -u)
# mygid=$(id -g)

# set +e
# uidentry=$(getent passwd $myuid)
# set -e

# if [ -z "$uidentry" ] ; then
#     if [ -w /etc/passwd ] ; then
#         echo "$myuid:x:$myuid:$mygid:${SPARK_USER_NAME:-anonymous uid}:$SPARK_HOME:/bin/false" >> /etc/passwd
#     else
#         echo "Container ENTRYPOINT failed to add passwd entry for anonymous UID"
#     fi
# fi

# # SPARK_CLASSPATH="$SPARK_CLASSPATH:${SPARK_HOME}/jars/*"
# SPARK_CLASSPATH="${SPARK_CLASSPATH:-}:${SPARK_HOME}/jars/*"


# env | grep SPARK_JAVA_OPT_ | sort -t_ -k4 -n | sed 's/[^=]*=\(.*\)/\1/g' > /tmp/java_opts.txt
# readarray -t SPARK_EXECUTOR_JAVA_OPTS < /tmp/java_opts.txt

# if [ -n "$SPARK_EXTRA_CLASSPATH" ]; then
#   SPARK_CLASSPATH="$SPARK_CLASSPATH:$SPARK_EXTRA_CLASSPATH"
# fi

# if ! [ -z ${PYSPARK_PYTHON+x} ]; then
#     export PYSPARK_PYTHON
# fi
# if ! [ -z ${PYSPARK_DRIVER_PYTHON+x} ]; then
#     export PYSPARK_DRIVER_PYTHON
# fi

# if [ -n "${HADOOP_HOME}" ] && [ -z "${SPARK_DIST_CLASSPATH}" ]; then
#   export SPARK_DIST_CLASSPATH="$($HADOOP_HOME/bin/hadoop classpath)"
# fi

# if ! [ -z ${HADOOP_CONF_DIR+x} ]; then
#   SPARK_CLASSPATH="$HADOOP_CONF_DIR:$SPARK_CLASSPATH";
# fi

# if ! [ -z ${SPARK_CONF_DIR+x} ]; then
#   SPARK_CLASSPATH="$SPARK_CONF_DIR:$SPARK_CLASSPATH";
# elif ! [ -z ${SPARK_HOME+x} ]; then
#   SPARK_CLASSPATH="$SPARK_HOME/conf:$SPARK_CLASSPATH";
# fi

# case "$1" in
#   driver)
#     shift 1
#     CMD=(
#       "$SPARK_HOME/bin/spark-submit"
#       --conf "spark.driver.bindAddress=$SPARK_DRIVER_BIND_ADDRESS"
#       --deploy-mode client
#       "$@"
#     )
#     ;;
#   executor)
#     shift 1
#     CMD=(
#       ${JAVA_HOME}/bin/java
#       "${SPARK_EXECUTOR_JAVA_OPTS[@]}"
#       -Xms$SPARK_EXECUTOR_MEMORY
#       -Xmx$SPARK_EXECUTOR_MEMORY
#       -cp "$SPARK_CLASSPATH:$SPARK_DIST_CLASSPATH"
#       org.apache.spark.executor.CoarseGrainedExecutorBackend
#       --driver-url $SPARK_DRIVER_URL
#       --executor-id $SPARK_EXECUTOR_ID
#       --cores $SPARK_EXECUTOR_CORES
#       --app-id $SPARK_APPLICATION_ID
#       --hostname $SPARK_EXECUTOR_POD_IP
#       --resourceProfileId $SPARK_RESOURCE_PROFILE_ID
#     )
#     ;;
#   *)
#     echo "Non-spark-on-k8s command provided, proceeding in pass-through mode..."
#     CMD=("$@")
#     ;;
# esac

# exec /sbin/tini -s -- "${CMD[@]}"

#!/bin/bash
set -e

ROLE=$1
shift

if [ "$ROLE" = "driver" ]; then
  exec "$SPARK_HOME/bin/spark-submit" "$@"
elif [ "$ROLE" = "executor" ]; then
  exec "$@"
else
  exec "$ROLE" "$@"
fi
