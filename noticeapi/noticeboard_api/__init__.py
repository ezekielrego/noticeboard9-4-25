try:
    import pymysql  # type: ignore
    pymysql.install_as_MySQLdb()
except Exception:
    # If PyMySQL isn't available, fall back silently; Django will raise a clearer error later.
    pass

