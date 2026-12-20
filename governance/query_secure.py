import sys
import json
from getpass import getpass
from trino.auth import BasicAuthentication
from trino.dbapi import connect

user = sys.argv[1]

with connect(
    host="localhost",
    port=8443,
    http_scheme="https",
    user=user,
    auth=BasicAuthentication(user, getpass("Password: ")),
    verify="infra/trino/secure/server.crt"
) as connection:
    cursor = connection.cursor()
    cursor.execute(sys.argv[2])
    print(json.dumps(cursor.fetchall(), default=str))
