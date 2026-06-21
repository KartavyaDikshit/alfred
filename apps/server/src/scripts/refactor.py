import os
import glob
import re

scripts_dir = "apps/server/src/scripts"
smoke_files = glob.glob(os.path.join(scripts_dir, "smoke-*.ts"))

functions_to_remove = [
    r'^async function findOrCreateSmokeUser\([^)]*\)(?:[\s\S]*?)^}',
    r'^async function pollUntil\([^)]*\)(?:[\s\S]*?)^}',
    r'^async function pollRun\([^)]*\)(?:[\s\S]*?)^}',
    r'^async function createSmokeRun\([^)]*\)(?:[\s\S]*?)^}',
    r'^function isTerminal\([^)]*\)(?:[\s\S]*?)^}',
    r'^function assert\([^)]*\)(?:[\s\S]*?)^}',
    r'^const POLL_INTERVAL_MS = \d+;$',
    r'^const POLL_TIMEOUT_MS = \d+;$',
]

for file_path in smoke_files:
    with open(file_path, "r") as f:
        content = f.read()

    original_content = content
    imports_needed = set()

    # Find which functions are used
    if re.search(r'\bfindOrCreateSmokeUser\b', content):
        imports_needed.add("findOrCreateSmokeUser")
    if re.search(r'\bpollUntil\b', content):
        imports_needed.add("pollUntil")
    if re.search(r'\bpollRun\b', content):
        imports_needed.add("pollRun")
    if re.search(r'\bcreateSmokeRun\b', content):
        imports_needed.add("createSmokeRun")
    if re.search(r'\bisTerminal\b', content):
        imports_needed.add("isTerminal")
    if re.search(r'\bassert\b', content):
        imports_needed.add("assert")
    if re.search(r'\bPOLL_INTERVAL_MS\b', content):
        imports_needed.add("POLL_INTERVAL_MS")
    if re.search(r'\bPOLL_TIMEOUT_MS\b', content):
        imports_needed.add("POLL_TIMEOUT_MS")

    if not imports_needed:
        continue

    # Remove the functions
    for pattern in functions_to_remove:
        content = re.sub(pattern, '', content, flags=re.MULTILINE)

    # For findOrCreateSmokeUser, it needs the email parameter.
    # We can just extract the email from the file content if it was defined,
    # or just use a generic one derived from the filename.
    filename = os.path.basename(file_path)
    base_name = filename.replace('.ts', '')
    email = f"{base_name}@alfred.local"
    
    # Replace calls to findOrCreateSmokeUser() with findOrCreateSmokeUser("email")
    content = re.sub(r'findOrCreateSmokeUser\(\)', f'findOrCreateSmokeUser("{email}")', content)

    # Some files use createSmokeRun(userId), we need to handle that.
    # Our helper uses createSmokeRun(userId: string, label: string, workflowSlug: string = "smoke-dispatch")
    # If the file had createSmokeRun(userId) without label, we should pass a label.
    # Let's just fix it if it's called with 1 arg: createSmokeRun(userId) -> createSmokeRun(userId, "smoke-test")
    # Using regex: \bcreateSmokeRun\(([^,]+)\) -> createSmokeRun(\1, "smoke-test")
    content = re.sub(r'\bcreateSmokeRun\(([^,]+)\)', r'createSmokeRun(\1, "smoke-test")', content)
    
    # Add imports at the top, right after the last import
    imports_str = f"import {{ {', '.join(sorted(imports_needed))} }} from \"./_smoke-helpers\";\n"
    
    # Insert after the last import, or at the top
    last_import_idx = content.rfind("import ")
    if last_import_idx != -1:
        end_of_last_import = content.find(";\n", last_import_idx) + 2
        if end_of_last_import == 1: # if semicolon is missing
            end_of_last_import = content.find("\n", last_import_idx) + 1
        content = content[:end_of_last_import] + imports_str + content[end_of_last_import:]
    else:
        content = imports_str + content

    # Clean up multiple blank lines
    content = re.sub(r'\n{3,}', '\n\n', content)

    with open(file_path, "w") as f:
        f.write(content)

    print(f"Refactored {filename}")
