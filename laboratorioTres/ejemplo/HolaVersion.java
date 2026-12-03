public class HolaVersion {
    public static void main(String[] args) {
        System.out.println("Laboratorio 3: compilacion y ejecucion correctas");
        System.out.println("Java activo: " + System.getProperty("java.version"));
        System.out.println("java.home: " + System.getProperty("java.home"));
        System.out.println("JAVA_HOME heredado: " + System.getenv("JAVA_HOME"));
    }
}
