import io.xdag.Wallet;
import io.xdag.config.DevnetConfig;
import io.xdag.crypto.bip.Bip39Mnemonic;
import io.xdag.crypto.keys.AddressUtils;
import io.xdag.crypto.keys.ECKeyPair;

public class WalletInit {
    public static void main(String[] args) throws Exception {
        String pw = args.length > 0 ? args[0] : "xrctestpass";
        DevnetConfig c = new DevnetConfig();
        c.changePara(new String[]{"-d"});
        c.setDir();
        Wallet w = new Wallet(c);
        if (!w.unlock(pw)) throw new IllegalStateException("unlock failed");
        if (!w.isHdWalletInitialized()) w.initializeHdWallet(Bip39Mnemonic.generateString());
        ECKeyPair k = w.addAccountWithNextHdKey();
        if (!w.flush()) throw new IllegalStateException("flush failed");
        System.out.println("ADDRESS=" + AddressUtils.toBase58Address(k));
        System.out.println("HEX=" + io.xdag.utils.BytesUtils.toHexString(AddressUtils.toBytesAddress(k).toArray()));
    }
}
