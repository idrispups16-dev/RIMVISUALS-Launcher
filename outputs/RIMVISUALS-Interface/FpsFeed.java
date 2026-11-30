import java.nio.file.Path;
import jdk.jfr.consumer.EventStream;

class FpsFeed {
    public static void main(String[] args) throws Exception {
        try (var feed = EventStream.openRepository(Path.of(args[0]))) {
            feed.onEvent("minecraft.ClientFps", event -> {
                int fps = event.getInt("fps");
                if (fps > 0) System.out.println(fps);
            });
            feed.start();
        }
    }
}
