package com.mishmar.hours;

import android.nfc.Tag;
import android.nfc.TagLostException;
import android.nfc.tech.IsoDep;

import net.sf.scuba.smartcards.CardService;

import org.jmrtd.BACKey;
import org.jmrtd.PassportService;
import org.jmrtd.lds.CardAccessFile;
import org.jmrtd.lds.PACEInfo;
import org.jmrtd.lds.SODFile;
import org.jmrtd.lds.SecurityInfo;
import org.jmrtd.lds.icao.DG1File;
import org.jmrtd.lds.icao.MRZInfo;
import org.json.JSONObject;

import java.io.InputStream;
import java.security.MessageDigest;
import java.security.Signature;
import java.security.cert.X509Certificate;
import java.util.Arrays;
import java.util.Collection;
import java.util.Map;

/**
 * Reads an ICAO 9303 chip (e-ID / e-passport) with the key printed in the code lines.
 * Only the text data group (DG1) and the security object (SOD) are read — never the biometric
 * groups (face DG2, fingerprints DG3), which are reserved for authorised government bodies.
 * Passive authentication: the DG1 hash must match the SOD, and the SOD signature must verify
 * with the document-signer certificate stored in it.
 */
final class ChipReader {
    private ChipReader() { }
    private static final int BLOCK = 224;

    static JSONObject read(Tag tag, String docNo, String dob, String exp) {
        JSONObject out = new JSONObject();
        IsoDep iso = IsoDep.get(tag);
        try {
            if (iso == null) { out.put("err", "other"); return out; }
            iso.setTimeout(15000);
            CardService cs = CardService.getInstance(iso);
            cs.open();
            PassportService ps = new PassportService(cs, 256, BLOCK, false, false);
            ps.open();
            BACKey key = new BACKey(docNo, dob, exp);
            boolean pace = false;
            try {
                CardAccessFile caf = new CardAccessFile(ps.getInputStream(PassportService.EF_CARD_ACCESS, BLOCK));
                Collection<SecurityInfo> infos = caf.getSecurityInfos();
                for (SecurityInfo si : infos) {
                    if (si instanceof PACEInfo) {
                        PACEInfo pi = (PACEInfo) si;
                        ps.doPACE(key, pi.getObjectIdentifier(), PACEInfo.toParameterSpec(pi.getParameterId()), null);
                        pace = true;
                        break;
                    }
                }
            } catch (Exception ignored) { }
            ps.sendSelectApplet(pace);
            if (!pace) {
                try {
                    ps.doBAC(key);
                } catch (Exception e) {
                    out.put("err", "access");
                    return out;
                }
            }
            DG1File dg1 = new DG1File(ps.getInputStream(PassportService.EF_DG1, BLOCK));
            SODFile sod = new SODFile(ps.getInputStream(PassportService.EF_SOD, BLOCK));
            MRZInfo mi = dg1.getMRZInfo();
            out.put("doc", mi.getDocumentNumber());
            out.put("dob", mi.getDateOfBirth());
            out.put("exp", mi.getDateOfExpiry());
            out.put("last", mi.getPrimaryIdentifier());
            out.put("first", mi.getSecondaryIdentifier());
            out.put("nat", mi.getNationality());
            out.put("state", mi.getIssuingState());
            out.put("pace", pace);
            // integrity: hash of DG1 must equal the value signed in the SOD
            try {
                Map<Integer, byte[]> hashes = sod.getDataGroupHashes();
                MessageDigest md = MessageDigest.getInstance(sod.getDigestAlgorithm());
                out.put("hashOk", Arrays.equals(md.digest(dg1.getEncoded()), hashes.get(1)));
            } catch (Exception e) { out.put("hashOk", false); out.put("hashErr", String.valueOf(e.getMessage())); }
            // authenticity: SOD signature with the document signer certificate
            try {
                X509Certificate cert = sod.getDocSigningCertificate();
                String alg = sod.getDigestEncryptionAlgorithm();
                Signature sig;
                try { sig = Signature.getInstance(alg); }
                catch (Exception e) { sig = Signature.getInstance(sod.getDigestAlgorithm().replace("-", "") + "withRSA"); }
                sig.initVerify(cert);
                sig.update(sod.getEContent());
                out.put("sigOk", sig.verify(sod.getEncryptedDigest()));
                String dn = cert.getIssuerX500Principal().getName();
                for (String part : dn.split(",")) {
                    String p2 = part.trim();
                    if (p2.startsWith("C=")) out.put("country", p2.substring(2));
                }
            } catch (Exception e) { out.put("sigErr", String.valueOf(e.getMessage())); }
            return out;
        } catch (TagLostException e) {
            try { out.put("err", "lost"); } catch (Exception ignored) { }
            return out;
        } catch (Exception e) {
            try {
                String m = String.valueOf(e.getMessage());
                out.put("err", (e instanceof TagLostException || m.contains("Tag was lost")) ? "lost" : "other");
                out.put("msg", m);
            } catch (Exception ignored) { }
            return out;
        } finally {
            try { iso.close(); } catch (Exception ignored) { }
        }
    }
}
