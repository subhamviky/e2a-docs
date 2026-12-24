"""Compiles and runs the Java samples of the documentation against the e2a-java version in pins.json.

    python tools/java.py       needs git and a JDK 21; downloads one library (slf4j-api), unless SLF4J_JAR names it
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLF4J = 'https://repo1.maven.org/maven2/org/slf4j/slf4j-api/2.0.17/slf4j-api-2.0.17.jar'
SAMPLE = re.compile(r'<!-- java -->\s*```java\n(?P<code>.*?)```.*?<!-- output -->\s*```text\n(?P<out>.*?)```', re.S)


def main():
    pin = json.loads((ROOT / 'pins.json').read_text())['java']
    home = os.environ.get('JAVA_HOME_21_X64')                   # set on GitHub's runners
    tool = lambda name: str(Path(home, 'bin', name)) if home else shutil.which(name) or sys.exit(f'{name} (JDK 21) is not installed')
    count = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run(['git', '-c', 'advice.detachedHead=false', 'clone', '-q', '--depth', '1', '--branch', pin['ref'],
                        f"https://github.com/{pin['repo']}.git", str(tmp / 'e2a')], check=True)
        jar = os.environ.get('SLF4J_JAR')
        if not jar:
            jar = str(tmp / 'slf4j.jar')
            urllib.request.urlretrieve(SLF4J, jar)
        core = [str(p) for p in (tmp / 'e2a/java/e2a-core/src/main/java').rglob('*.java')]
        subprocess.run([tool('javac'), '-nowarn', '-d', str(tmp / 'core'), '-cp', jar, *core], check=True)
        for page in sorted((ROOT / 'docs').rglob('*.md')):
            for m in SAMPLE.finditer(page.read_text()):
                count += 1
                folder = tmp / f'sample{count}'
                folder.mkdir()
                (folder / 'Main.java').write_text(m['code'])
                path = os.pathsep.join([str(tmp / 'core'), jar, str(folder)])
                subprocess.run([tool('javac'), '-d', str(folder), '-cp', path, str(folder / 'Main.java')], check=True)
                got = subprocess.run([tool('java'), '-cp', path, 'Main'], check=True, capture_output=True, text=True).stdout
                if got.strip() != m['out'].strip():
                    sys.exit(f'{page.relative_to(ROOT)}: expected\n{m["out"]}\ngot\n{got}')
    if not count:
        sys.exit('no Java sample found')
    print(f"{count} Java sample(s) run on e2a-java {pin['version']}")


if __name__ == '__main__':
    main()
