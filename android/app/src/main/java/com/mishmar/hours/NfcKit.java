package com.mishmar.hours;

import android.nfc.NdefMessage;
import android.nfc.NdefRecord;
import android.nfc.Tag;
import android.nfc.tech.IsoDep;
import android.nfc.tech.Ndef;
import android.nfc.tech.NdefFormatable;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.List;
import java.util.Random;

/**
 * NFC helpers.
 * - readCard: reads a contactless bank card only to fill the wallet card form. Only the last 4 digits,
 *   the expiry month and the card network leave this class; the full number is never returned or stored.
 * - readTag / writeTag: NDEF stickers and cards (account code, worker card, workplace tag).
 */
final class NfcKit {
    private NfcKit() { }

    /* ---------------- bank card (EMV contactless, read only) ---------------- */

    private static final String[] KNOWN_AIDS = {
            "A0000000031010", "A0000000032010", "A0000000041010", "A0000000043060",
            "A00000002501", "A0000001523010", "A0000000651010"
    };

    static JSONObject readCard(Tag tag) {
        JSONObject out = new JSONObject();
        IsoDep d = IsoDep.get(tag);
        try {
            if (d == null) { out.put("err", "notcard"); return out; }
            d.connect();
            d.setTimeout(6000);
            List<byte[]> aids = new ArrayList<>();
            byte[] r = tx(d, select("2PAY.SYS.DDF01".getBytes(StandardCharsets.US_ASCII)));
            if (ok(r)) aids.addAll(findAll(body(r), 0x4F));
            if (aids.isEmpty()) for (String h : KNOWN_AIDS) aids.add(hex(h));
            String[] got = new String[3]; // pan, expiry YYMM, holder
            String aidHex = "";
            for (byte[] aid : aids) {
                r = tx(d, select(aid));
                if (!ok(r)) continue;
                aidHex = toHex(aid);
                byte[] fci = body(r);
                byte[] pdol = find(fci, 0x9F38);
                byte[][] ttqs = {{(byte) 0xB6, 0x20, (byte) 0xC0, 0x00}, {0x36, 0x00, 0x00, 0x00}};
                byte[] afl = null;
                for (byte[] ttq : ttqs) {
                    byte[] pd = buildPdol(pdol, ttq);
                    ByteArrayOutputStream c = new ByteArrayOutputStream();
                    c.write(0x80); c.write(0xA8); c.write(0); c.write(0);
                    c.write(pd.length + 2); c.write(0x83); c.write(pd.length);
                    c.write(pd, 0, pd.length); c.write(0);
                    r = tx(d, c.toByteArray());
                    if (ok(r)) {
                        byte[] b = body(r);
                        scan(b, got);
                        byte[] f1 = find(b, 0x80);
                        if (f1 != null && f1.length > 2) afl = Arrays.copyOfRange(f1, 2, f1.length);
                        byte[] f2 = find(b, 0x94);
                        if (f2 != null) afl = f2;
                        break;
                    }
                }
                if (afl != null) {
                    for (int i = 0; i + 3 < afl.length && (got[0] == null || got[1] == null); i += 4) {
                        int sfi = (afl[i] & 0xFF) >> 3, first = afl[i + 1] & 0xFF, last = afl[i + 2] & 0xFF;
                        for (int rec = first; rec <= last && rec > 0; rec++) readRec(d, sfi, rec, got);
                    }
                }
                if (got[0] == null) { // some cards let us read without the GPO step
                    for (int sfi = 1; sfi <= 4 && got[0] == null; sfi++)
                        for (int rec = 1; rec <= 4 && got[0] == null; rec++) readRec(d, sfi, rec, got);
                }
                if (got[0] != null) break;
            }
            if (got[0] == null || got[0].length() < 12) { out.put("err", "noread"); return out; }
            String pan = got[0];
            out.put("last4", pan.substring(pan.length() - 4));
            out.put("net", network(pan, aidHex));
            if (got[1] != null) out.put("exp", got[1]);
            if (got[2] != null) out.put("holder", got[2]);
            got[0] = null;
            out.put("ok", true);
        } catch (android.nfc.TagLostException e) {
            try { out.put("err", "lost"); } catch (Exception ignored) { }
        } catch (Exception e) {
            try { out.put("err", "other"); } catch (Exception ignored) { }
        } finally {
            try { if (d != null) d.close(); } catch (Exception ignored) { }
        }
        return out;
    }

    private static void readRec(IsoDep d, int sfi, int rec, String[] got) {
        try {
            byte[] r = tx(d, new byte[]{0x00, (byte) 0xB2, (byte) rec, (byte) ((sfi << 3) | 4), 0x00});
            if (ok(r)) scan(body(r), got);
        } catch (Exception ignored) { }
    }

    /** pulls the number, expiry and name out of any record */
    private static void scan(byte[] b, String[] got) {
        byte[] t2 = find(b, 0x57);
        if (t2 == null) t2 = find(b, 0x9F6B);
        if (t2 != null) {
            String s = toHex(t2);
            int k = s.indexOf('D');
            if (k > 11) {
                if (got[0] == null) got[0] = s.substring(0, k);
                if (got[1] == null && s.length() >= k + 5) got[1] = s.substring(k + 1, k + 5);
            }
        }
        byte[] pan = find(b, 0x5A);
        if (pan != null && got[0] == null) got[0] = toHex(pan).replace("F", "");
        byte[] ex = find(b, 0x5F24);
        if (ex != null && ex.length >= 2) got[1] = toHex(ex).substring(0, 4);
        byte[] nm = find(b, 0x5F20);
        if (nm != null && got[2] == null) {
            String n = new String(nm, StandardCharsets.ISO_8859_1).replace('/', ' ').trim();
            if (n.length() > 1 && !n.toUpperCase().contains("CARDHOLDER") && !n.toUpperCase().contains("CARD HOLDER")) got[2] = n;
        }
    }

    private static String network(String pan, String aid) {
        int p2 = Integer.parseInt(pan.substring(0, 2)), p4 = Integer.parseInt(pan.substring(0, 4));
        if (pan.startsWith("4")) return "visa";
        if ((p2 >= 51 && p2 <= 55) || (p4 >= 2221 && p4 <= 2720)) return "mc";
        if (p2 == 34 || p2 == 37) return "amex";
        if (p2 == 36 || p2 == 38 || p2 == 30) return "diners";
        if (aid.startsWith("A000000003")) return "visa";
        if (aid.startsWith("A000000004")) return "mc";
        if (aid.startsWith("A000000025")) return "amex";
        return "other";
    }

    private static byte[] buildPdol(byte[] pdol, byte[] ttq) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        if (pdol == null) return o.toByteArray();
        Calendar c = Calendar.getInstance();
        int i = 0;
        while (i < pdol.length) {
            int tg = pdol[i++] & 0xFF;
            if ((tg & 0x1F) == 0x1F) {
                do { tg = (tg << 8) | (pdol[i] & 0xFF); } while ((pdol[i++] & 0x80) != 0 && i < pdol.length);
            }
            if (i >= pdol.length) break;
            int len = pdol[i++] & 0xFF;
            byte[] v;
            switch (tg) {
                case 0x9F66: v = ttq; break;
                case 0x9F1A: case 0x5F2A: v = new byte[]{0x03, 0x76}; break; // Israel / ILS
                case 0x9A: v = new byte[]{bcd(c.get(Calendar.YEAR) % 100), bcd(c.get(Calendar.MONTH) + 1), bcd(c.get(Calendar.DAY_OF_MONTH))}; break;
                case 0x9F37: v = new byte[4]; new Random().nextBytes(v); break;
                case 0x9F35: v = new byte[]{0x22}; break;
                case 0x9F02: v = new byte[]{0, 0, 0, 0, 0, 1}; break;
                default: v = new byte[len];
            }
            byte[] w = new byte[len];
            System.arraycopy(v, 0, w, 0, Math.min(len, v.length));
            o.write(w, 0, len);
        }
        return o.toByteArray();
    }

    private static byte bcd(int n) { return (byte) (((n / 10) << 4) | (n % 10)); }

    private static byte[] select(byte[] aid) {
        byte[] c = new byte[aid.length + 6];
        c[0] = 0x00; c[1] = (byte) 0xA4; c[2] = 0x04; c[3] = 0x00; c[4] = (byte) aid.length;
        System.arraycopy(aid, 0, c, 5, aid.length);
        c[c.length - 1] = 0x00;
        return c;
    }

    private static byte[] tx(IsoDep d, byte[] cmd) throws java.io.IOException {
        byte[] r = d.transceive(cmd);
        if (r != null && r.length >= 2) {
            int s1 = r[r.length - 2] & 0xFF, s2 = r[r.length - 1] & 0xFF;
            if (s1 == 0x6C) {
                byte[] c2 = cmd.clone();
                c2[c2.length - 1] = (byte) s2;
                r = d.transceive(c2);
            } else if (s1 == 0x61) {
                ByteArrayOutputStream o = new ByteArrayOutputStream();
                o.write(r, 0, r.length - 2);
                byte[] more = d.transceive(new byte[]{0x00, (byte) 0xC0, 0x00, 0x00, (byte) s2});
                o.write(more, 0, more.length);
                r = o.toByteArray();
            }
        }
        return r;
    }

    private static boolean ok(byte[] r) {
        return r != null && r.length >= 2 && (r[r.length - 2] & 0xFF) == 0x90 && r[r.length - 1] == 0x00;
    }

    private static byte[] body(byte[] r) { return Arrays.copyOf(r, r.length - 2); }

    /* --- tiny BER-TLV reader --- */
    private static byte[] find(byte[] b, int want) {
        List<byte[]> l = new ArrayList<>();
        walk(b, 0, b == null ? 0 : b.length, want, l, true);
        return l.isEmpty() ? null : l.get(0);
    }

    private static List<byte[]> findAll(byte[] b, int want) {
        List<byte[]> l = new ArrayList<>();
        walk(b, 0, b == null ? 0 : b.length, want, l, false);
        return l;
    }

    private static void walk(byte[] b, int s, int e, int want, List<byte[]> out, boolean one) {
        int i = s;
        while (i < e) {
            int first = b[i] & 0xFF;
            if (first == 0x00 || first == 0xFF) { i++; continue; }
            int tg = b[i++] & 0xFF;
            if ((tg & 0x1F) == 0x1F) {
                while (i < e) { int x = b[i++] & 0xFF; tg = (tg << 8) | x; if ((x & 0x80) == 0) break; }
            }
            if (i >= e) return;
            int len = b[i++] & 0xFF;
            if (len == 0x81) { if (i >= e) return; len = b[i++] & 0xFF; }
            else if (len == 0x82) { if (i + 1 >= e) return; len = ((b[i] & 0xFF) << 8) | (b[i + 1] & 0xFF); i += 2; }
            else if (len > 0x82) return;
            if (i + len > e) return;
            if (tg == want) { out.add(Arrays.copyOfRange(b, i, i + len)); if (one) return; }
            if ((first & 0x20) != 0) walk(b, i, i + len, want, out, one);
            if (one && !out.isEmpty()) return;
            i += len;
        }
    }

    private static byte[] hex(String h) {
        byte[] o = new byte[h.length() / 2];
        for (int i = 0; i < o.length; i++) o[i] = (byte) Integer.parseInt(h.substring(i * 2, i * 2 + 2), 16);
        return o;
    }

    private static String toHex(byte[] b) {
        StringBuilder s = new StringBuilder();
        for (byte x : b) s.append(String.format("%02X", x));
        return s.toString();
    }

    /* ---------------- NDEF stickers / cards ---------------- */

    static JSONObject parse(NdefMessage m) {
        JSONObject o = new JSONObject();
        try {
            if (m == null) return o;
            for (NdefRecord r : m.getRecords()) {
                short tnf = r.getTnf();
                byte[] type = r.getType();
                if (tnf == NdefRecord.TNF_WELL_KNOWN && Arrays.equals(type, NdefRecord.RTD_URI)) {
                    if (!o.has("uri")) { android.net.Uri u = r.toUri(); if (u != null) o.put("uri", u.toString()); }
                } else if (tnf == NdefRecord.TNF_WELL_KNOWN && Arrays.equals(type, NdefRecord.RTD_TEXT)) {
                    byte[] p = r.getPayload();
                    if (p.length > 0 && !o.has("text")) {
                        int ll = p[0] & 0x3F;
                        boolean u16 = (p[0] & 0x80) != 0;
                        o.put("text", new String(p, 1 + ll, p.length - 1 - ll, u16 ? StandardCharsets.UTF_16 : StandardCharsets.UTF_8));
                    }
                } else if (tnf == NdefRecord.TNF_ABSOLUTE_URI && !o.has("uri")) {
                    o.put("uri", new String(type, StandardCharsets.UTF_8));
                } else if (tnf == NdefRecord.TNF_MIME_MEDIA && !o.has("text")) {
                    o.put("text", new String(r.getPayload(), StandardCharsets.UTF_8));
                }
            }
        } catch (Exception ignored) { }
        return o;
    }

    static JSONObject readTag(Tag tag) {
        JSONObject o = new JSONObject();
        Ndef n = Ndef.get(tag);
        try {
            if (n == null) {
                o.put("err", NdefFormatable.get(tag) != null ? "empty" : "notndef");
                o.put("id", toHex(tag.getId()));
                return o;
            }
            NdefMessage m = n.getCachedNdefMessage();
            if (m == null) { n.connect(); m = n.getNdefMessage(); }
            o = parse(m);
            if (!o.has("uri") && !o.has("text")) o.put("err", "empty");
            o.put("id", toHex(tag.getId()));
        } catch (Exception e) {
            try { o.put("err", "other"); } catch (Exception ignored) { }
        } finally {
            try { n.close(); } catch (Exception ignored) { }
        }
        return o;
    }

    static JSONObject writeTag(Tag tag, String uri, String text) {
        JSONObject o = new JSONObject();
        try {
            List<NdefRecord> rs = new ArrayList<>();
            rs.add(NdefRecord.createUri(uri));
            if (text != null && !text.isEmpty()) rs.add(NdefRecord.createTextRecord("he", text));
            NdefMessage m = new NdefMessage(rs.toArray(new NdefRecord[0]));
            int size = m.toByteArray().length;
            Ndef n = Ndef.get(tag);
            if (n != null) {
                try {
                    n.connect();
                    if (!n.isWritable()) { o.put("err", "ro"); return o; }
                    if (n.getMaxSize() < size) { o.put("err", "small"); o.put("need", size); o.put("max", n.getMaxSize()); return o; }
                    n.writeNdefMessage(m);
                    o.put("ok", true);
                } finally { try { n.close(); } catch (Exception ignored) { } }
                return o;
            }
            NdefFormatable f = NdefFormatable.get(tag);
            if (f != null) {
                try { f.connect(); f.format(m); o.put("ok", true); }
                finally { try { f.close(); } catch (Exception ignored) { } }
                return o;
            }
            o.put("err", "notndef");
        } catch (android.nfc.TagLostException e) {
            try { o.put("err", "lost"); } catch (Exception ignored) { }
        } catch (Exception e) {
            try { o.put("err", "other"); } catch (Exception ignored) { }
        }
        return o;
    }
}
