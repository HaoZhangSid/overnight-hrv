plugins {
    `java-library`
    jacoco
    id("com.diffplug.spotless") version "8.12.0"
}

group = "io.github.overnighthrv"
version = "0.1.0-SNAPSHOT"

// A library should target the oldest Java release its consumers still use, so it compiles for
// Java 17 (LTS). CI also runs the tests on newer LTS releases to prove forward compatibility.
val baselineJavaVersion = 17
val testJavaVersion =
    providers.gradleProperty("testJavaVersion").map(String::toInt).orElse(baselineJavaVersion)

java {
    toolchain {
        languageVersion = JavaLanguageVersion.of(baselineJavaVersion)
    }
    withJavadocJar()
    withSourcesJar()
}

repositories {
    mavenCentral()
}

dependencies {
    testImplementation(platform("org.junit:junit-bom:6.1.3"))
    testImplementation("org.junit.jupiter:junit-jupiter")
    testRuntimeOnly("org.junit.platform:junit-platform-launcher")
    // Only for reading the golden test vectors; the library itself has no dependencies.
    testImplementation("com.fasterxml.jackson.core:jackson-databind:2.23.1")
}

// Golden test vectors are produced by the Python reference and shared by all implementations.
val goldenDir = layout.projectDirectory.dir("../golden")

tasks.withType<JavaCompile>().configureEach {
    options.encoding = "UTF-8"
    // Every compiler warning fails the build, so the code base stays warning-free.
    options.compilerArgs.addAll(listOf("-Xlint:all", "-Werror"))
}

tasks.javadoc {
    (options as StandardJavadocDocletOptions).apply {
        encoding = "UTF-8"
        // Missing or broken Javadoc on the public API fails the build.
        addBooleanOption("Xdoclint:all", true)
        addBooleanOption("Werror", true)
    }
}

tasks.test {
    useJUnitPlatform()
    javaLauncher =
        javaToolchains.launcherFor {
            languageVersion = testJavaVersion.map { JavaLanguageVersion.of(it) }
        }
    inputs.dir(goldenDir).withPropertyName("goldenDir")
    systemProperty("overnighthrv.goldenDir", goldenDir.asFile.absolutePath)
    finalizedBy(tasks.jacocoTestReport)
}

tasks.jacocoTestReport {
    reports {
        xml.required = true
        html.required = true
    }
}

spotless {
    java {
        // The newest version that still runs on JDK 17, the JDK this project targets.
        googleJavaFormat("1.28.0")
        removeUnusedImports()
        trimTrailingWhitespace()
        endWithNewline()
    }
    kotlinGradle {
        trimTrailingWhitespace()
        endWithNewline()
    }
}

tasks.check {
    dependsOn(tasks.spotlessCheck, tasks.javadoc)
}
