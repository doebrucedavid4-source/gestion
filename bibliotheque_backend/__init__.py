try:
    import pymysql

    pymysql.install_as_MySQLdb()
except Exception:
    # Permet de lancer le projet même si PyMySQL n'est pas encore installé.
    pass
