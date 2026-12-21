import java.io.File;
import java.io.FileOutputStream;
import org.pentaho.reporting.engine.classic.core.ClassicEngineBoot;
import org.pentaho.reporting.engine.classic.core.MasterReport;
import org.pentaho.reporting.engine.classic.core.modules.output.pageable.pdf.PdfReportUtil;
import org.pentaho.reporting.libraries.resourceloader.Resource;
import org.pentaho.reporting.libraries.resourceloader.ResourceManager;

/**
 * Rendu headless d'un rapport Pentaho Report Designer (.prpt) en PDF avec le moteur
 * Pentaho Reporting 9.4. Usage :
 *   PrdRender <input.prpt> <output.pdf> [param=valeur ...]
 */
public class PrdRender {
    public static void main(String[] args) throws Exception {
        if (args.length < 2) {
            System.err.println("usage: PrdRender <input.prpt> <output.pdf> [param=value ...]");
            System.exit(1);
        }
        System.setProperty("org.apache.commons.logging.Log", "org.apache.commons.logging.impl.NoOpLog");
        ClassicEngineBoot.getInstance().start();
        ResourceManager manager = new ResourceManager();
        manager.registerDefaults();
        Resource res = manager.createDirectly(new File(args[0]).toURI().toURL(), MasterReport.class);
        MasterReport report = (MasterReport) res.getResource();
        for (int i = 2; i < args.length; i++) {
            int p = args[i].indexOf('=');
            if (p > 0) {
                String name = args[i].substring(0, p);
                String value = args[i].substring(p + 1);
                report.getParameterValues().put(name, value);
                System.out.println("PARAM " + name + "=" + value);
            }
        }
        try (FileOutputStream fos = new FileOutputStream(args[1])) {
            PdfReportUtil.createPDF(report, fos);
        }
        System.out.println("OK " + args[1]);
    }
}
