/* int: XML parsing and XSLT transformation with libxml2 + libxslt (Chromium's XML stack), the work of
 * 523.xalancbmk. A generated 40,000-item catalog (~9 MB) is parsed and transformed into an HTML report:
 * key-based grouping, sorting, sums, number formatting and string functions. Checksum: the output. */
#include "harness.h"
#include <libxml/parser.h>
#include <libxslt/xslt.h>
#include <libxslt/xsltInternals.h>
#include <libxslt/transform.h>
#include <libxslt/xsltutils.h>

static const char XSL[] =
    "<xsl:stylesheet version='1.0' xmlns:xsl='http://www.w3.org/1999/XSL/Transform'>"
    "<xsl:output method='html' indent='no'/>"
    "<xsl:key name='bycat' match='item' use='@cat'/>"
    "<xsl:key name='byvendor' match='item' use='vendor'/>"
    "<xsl:template match='/catalog'>"
    "<html><body><h1>Report</h1>"
    "<xsl:for-each select='item[generate-id()=generate-id(key(\"bycat\",@cat)[1])]'>"
    "<xsl:sort select='@cat'/>"
    "<xsl:variable name='g' select='key(\"bycat\",@cat)'/>"
    "<h2><xsl:value-of select='translate(@cat,\"abcdefghijklmnopqrstuvwxyz\",\"ABCDEFGHIJKLMNOPQRSTUVWXYZ\")'/></h2>"
    "<p>count <xsl:value-of select='count($g)'/>, total <xsl:value-of select='format-number(sum($g/@price),\"#,##0.00\")'/></p>"
    "<table><xsl:for-each select='$g'><xsl:sort select='@price' data-type='number' order='descending'/>"
    "<xsl:if test='position() &lt;= 40'><tr><td><xsl:value-of select='@id'/></td>"
    "<td><xsl:value-of select='concat(substring(name,1,12),\"/\",vendor)'/></td>"
    "<td><xsl:value-of select='format-number(@price * (1 + @tax div 100),\"0.00\")'/></td>"
    "<td><xsl:value-of select='count(tags/t)'/>:<xsl:for-each select='tags/t'><xsl:value-of select='.'/>"
    "<xsl:if test='position()!=last()'>,</xsl:if></xsl:for-each></td></tr></xsl:if></xsl:for-each></table>"
    "</xsl:for-each>"
    "<h2>Vendors</h2><ul><xsl:for-each select='item[generate-id()=generate-id(key(\"byvendor\",vendor)[1])]'>"
    "<xsl:sort select='vendor'/><li><xsl:value-of select='vendor'/>: "
    "<xsl:value-of select='count(key(\"byvendor\",vendor)[contains(desc,\"sor\")])'/></li></xsl:for-each></ul>"
    "</body></html></xsl:template></xsl:stylesheet>";

static void word(h_rng *r, char *out, int syl) {
  static const char *s[] = {"ka", "ri", "to", "mel", "an", "sor", "vi", "de", "lu", "pa", "gor", "en", "ti", "bra", "os", "ne"};
  for (int i = 0; i < syl; i++) strcat(out, s[h_next(r) & 15]);
}

static uint64_t run(const char *in, int scale) {
  (void)in;
  size_t cap = 16u << 20, len = 0;
  char *doc = malloc(cap);
  h_rng r = {23};
  len += sprintf(doc + len, "<?xml version='1.0'?><catalog>");
  for (int i = 0; i < 40000; i++) {
    char name[64] = "", vendor[32] = "", desc[256] = "";
    word(&r, name, 3 + (int)(h_next(&r) % 3));
    word(&r, vendor, 2);
    for (int k = 0; k < 8; k++) { word(&r, desc, 2 + (int)(h_next(&r) % 3)); strcat(desc, " "); }
    len += sprintf(doc + len, "<item id='i%d' cat='c%02d' price='%d.%02d' tax='%d'><name>%s</name><vendor>%s</vendor>"
                   "<desc>%s</desc><tags>", i, (int)(h_next(&r) % 37), (int)(h_next(&r) % 900), (int)(h_next(&r) % 100),
                   (int)(h_next(&r) % 25), name, vendor, desc);
    int nt = (int)(h_next(&r) % 5);
    for (int k = 0; k < nt; k++) len += sprintf(doc + len, "<t>t%d</t>", (int)(h_next(&r) % 60));
    len += sprintf(doc + len, "</tags></item>");
  }
  len += sprintf(doc + len, "</catalog>");
  xmlDocPtr sdoc = xmlReadMemory(XSL, (int)strlen(XSL), "s.xsl", NULL, 0);
  xsltStylesheetPtr st = xsltParseStylesheetDoc(sdoc);
  if (!st) h_fail("stylesheet");
  uint64_t ck = H_FNV0;
  for (int rep = 0; rep < scale; rep++) {
    xmlDocPtr d = xmlReadMemory(doc, (int)len, "c.xml", NULL, XML_PARSE_NOBLANKS);
    if (!d) h_fail("parse");
    xmlDocPtr res = xsltApplyStylesheet(st, d, NULL);
    if (!res) h_fail("transform");
    xmlChar *out; int olen;
    xsltSaveResultToString(&out, &olen, res, st);
    if (rep == 0) ck = h_fnv(h_fnv(ck, out, olen), &olen, sizeof olen);
    xmlFree(out);
    xmlFreeDoc(res);
    xmlFreeDoc(d);
  }
  xsltFreeStylesheet(st);
  return ck;
}
H_MAIN("xslt")
