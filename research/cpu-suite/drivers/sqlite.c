/* int: SQL database engine. In-memory database: bulk inserts, two indexes, joins, aggregates,
 * correlated subqueries, LIKE scans, updates and deletes. Checksum: every result row as text. */
#include "harness.h"
#include "sqlite3.h"

static uint64_t ck;
static int cb(void *u, int n, char **v, char **c) {
  (void)u; (void)c;
  for (int i = 0; i < n; i++) ck = v[i] ? h_fnv(ck, v[i], strlen(v[i]) + 1) : h_fnv(ck, "\1", 1);
  return 0;
}
static void ex(sqlite3 *db, const char *sql) {
  char *e = 0;
  if (sqlite3_exec(db, sql, cb, 0, &e) != SQLITE_OK) { fprintf(stderr, "%s\n%s\n", sql, e); h_fail("sql"); }
}
static void word(h_rng *r, char *out, int syl) {
  static const char *s[] = {"ka", "ri", "to", "mel", "an", "sor", "vi", "de", "lu", "pa", "gor", "en", "ti", "bra", "os", "ne"};
  out[0] = 0;
  for (int i = 0; i < syl; i++) strcat(out, s[h_next(r) & 15]);
}

static uint64_t run(const char *in, int scale) {
  (void)in;
  ck = H_FNV0;
  sqlite3 *db;
  sqlite3_initialize();
  if (sqlite3_open(":memory:", &db) != SQLITE_OK) h_fail("open");
  ex(db, "PRAGMA cache_size=-262144");
  ex(db, "CREATE TABLE customer(id INTEGER PRIMARY KEY, name TEXT, city TEXT, segment INT)");
  ex(db, "CREATE TABLE orders(id INTEGER PRIMARY KEY, cust INT, day INT, amount REAL, note TEXT)");
  h_rng r = {20261210};
  int nc = 25000, no = 120000 * scale;
  sqlite3_stmt *st;
  char a[64], b[64], note[96];
  ex(db, "BEGIN");
  sqlite3_prepare_v2(db, "INSERT INTO customer VALUES(?,?,?,?)", -1, &st, 0);
  for (int i = 1; i <= nc; i++) {
    word(&r, a, 2 + (int)(h_next(&r) % 3));
    word(&r, b, 2);
    sqlite3_bind_int(st, 1, i);
    sqlite3_bind_text(st, 2, a, -1, SQLITE_TRANSIENT);
    sqlite3_bind_text(st, 3, b, -1, SQLITE_TRANSIENT);
    sqlite3_bind_int(st, 4, (int)(h_next(&r) % 7));
    if (sqlite3_step(st) != SQLITE_DONE) h_fail("insert customer");
    sqlite3_reset(st);
  }
  sqlite3_finalize(st);
  sqlite3_prepare_v2(db, "INSERT INTO orders VALUES(?,?,?,?,?)", -1, &st, 0);
  for (int i = 1; i <= no; i++) {
    word(&r, note, 3 + (int)(h_next(&r) % 6));
    sqlite3_bind_int(st, 1, i);
    sqlite3_bind_int(st, 2, 1 + (int)(h_next(&r) % nc));
    sqlite3_bind_int(st, 3, (int)(h_next(&r) % 365));
    sqlite3_bind_double(st, 4, (double)(h_next(&r) % 100000) / 100.0);
    sqlite3_bind_text(st, 5, note, -1, SQLITE_TRANSIENT);
    if (sqlite3_step(st) != SQLITE_DONE) h_fail("insert order");
    sqlite3_reset(st);
  }
  sqlite3_finalize(st);
  ex(db, "COMMIT");
  ex(db, "CREATE INDEX orders_cust ON orders(cust)");
  ex(db, "CREATE INDEX orders_day ON orders(day, amount)");
  ex(db, "SELECT c.city, count(*), round(sum(o.amount),2) FROM orders o JOIN customer c ON c.id=o.cust "
         "GROUP BY c.city ORDER BY 3 DESC, 1");
  ex(db, "SELECT segment, round(avg(amount),4), max(amount) FROM orders o JOIN customer c ON c.id=o.cust "
         "WHERE day BETWEEN 100 AND 200 GROUP BY segment ORDER BY segment");
  ex(db, "SELECT name, round(total,2) FROM (SELECT cust, sum(amount) total FROM orders GROUP BY cust) "
         "JOIN customer ON id=cust ORDER BY total DESC, name LIMIT 100");
  ex(db, "SELECT count(*) FROM orders WHERE note LIKE '%gorbra%'");
  ex(db, "SELECT day, count(DISTINCT cust) FROM orders GROUP BY day ORDER BY day");
  ex(db, "SELECT o.cust, o.day, round((SELECT sum(p.amount) FROM orders p WHERE p.cust=o.cust AND p.day<=o.day),2) "
         "FROM orders o WHERE o.cust < 1500 ORDER BY o.cust, o.day, o.id");
  ex(db, "UPDATE orders SET amount = amount * 1.05 WHERE day % 7 = 3");
  ex(db, "DELETE FROM orders WHERE amount < 50");
  ex(db, "SELECT substr(name,1,3) k, count(*), round(sum(amount),2) FROM customer JOIN orders ON cust=customer.id "
         "GROUP BY k ORDER BY k");
  ex(db, "SELECT city, group_concat(name, ',') FROM (SELECT * FROM customer WHERE segment=3 ORDER BY name) "
         "GROUP BY city ORDER BY city LIMIT 200");
  ex(db, "SELECT count(*), round(sum(amount),2) FROM orders");
  sqlite3_close(db);
  return ck;
}
H_MAIN("sqlite")
