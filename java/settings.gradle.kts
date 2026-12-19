plugins {
    // Lets Gradle download a missing JDK, e.g. when tests run on a newer Java release.
    id("org.gradle.toolchains.foojay-resolver-convention") version "1.0.0"
}

rootProject.name = "overnight-hrv"
