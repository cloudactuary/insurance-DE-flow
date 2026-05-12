FROM apache/hadoop:3.4.0

USER root

# Apply Python 3 compatibility fix
RUN sed -i 's/for key, val in props:/for key, val in props.items():/g' /opt/transformation.py

# Fix starter script: 
# 1. Change format check from "directory missing" to "directory lacks metadata"
# 2. Add recursive chown to ensure the hadoop user can always write to the volumes
RUN sed -i 's|if \[ ! -d "$ENSURE_NAMENODE_DIR" \]; then|if [ -n "$ENSURE_NAMENODE_DIR" ] \&\& [ ! -f "$ENSURE_NAMENODE_DIR/current/VERSION" ]; then|g' /opt/starter.sh \
    && sed -i '/sudo chmod o+rwx \/data/a sudo chown -R hadoop:users /hadoop/dfs' /opt/starter.sh

USER hadoop

