"""
SmartFace Django config package.
Initializes PyMySQL as a drop-in replacement for MySQLdb when mysqlclient is not used.
This avoids C-extension build failures on Windows with Python 3.14.
"""
try:
    import pymysql

    pymysql.version_info = (2, 2, 1, "final", 0)
    pymysql.install_as_MySQLdb()
except ImportError:
    # mysqlclient or sqlite mode may be used instead
    pass
