#!/usr/bin/env python3

import csv
import os
import glob
import re
from SCons.Script import Import

# PlatformIO build environment
Import("env")

def read_csv_file(filepath):
    """Read CSV file and return list of test vectors."""
    test_vectors = []
    with open(filepath, 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            test_vectors.append(row)
    return test_vectors

def get_operation_from_filename(filename):
    """Extract operation type from filename."""
    basename = os.path.basename(filename).lower()
    if 'addition' in basename:
        return 'FADD_S'
    elif 'multiplication' in basename:
        return 'FMUL_S'
    elif 'division' in basename:
        return 'FDIV_S'
    elif 'sqrt' in basename:
        return 'FSQRT_S'
    else:
        return 'UNKNOWN'

def generate_test_calls(csv_files, max_tests_per_operation=100):
    """Generate C test function calls from CSV data."""
    test_calls = []
    test_num = 1

    for csv_file in csv_files:
        operation = get_operation_from_filename(csv_file)
        test_vectors = read_csv_file(csv_file)

        # Limit number of tests per operation
        if max_tests_per_operation > 0:
            test_vectors = test_vectors[:max_tests_per_operation]

        for vector in test_vectors:
            if operation == 'FSQRT_S':
                x_hex = vector['X']
                z_hex = vector['Z']
                test_call = f"    test_fp_op2_s_hex({test_num}, {operation}, 0x{z_hex}, 0x{x_hex}, 0x{x_hex}, 0x00);"
            else:
                x_hex = vector['X']
                y_hex = vector['Y']
                z_hex = vector['Z']
                test_call = f"    test_fp_op2_s_hex({test_num}, {operation}, 0x{z_hex}, 0x{x_hex}, 0x{y_hex}, 0x00);"

            test_calls.append(test_call)
            test_num += 1

    return test_calls

def backup_main_c():
    """Create a backup of main.c before modification."""
    main_c_path = 'src/main.c'
    backup_path = 'src/main.c.backup'
    
    if os.path.exists(main_c_path):
        with open(main_c_path, 'r') as src:
            content = src.read()
        with open(backup_path, 'w') as dst:
            dst.write(content)
        print(f"Backed up {main_c_path} to {backup_path}")

def restore_main_c():
    """Restore main.c from backup after build."""
    main_c_path = 'src/main.c'
    backup_path = 'src/main.c.backup'
    
    if os.path.exists(backup_path):
        with open(backup_path, 'r') as src:
            content = src.read()
        with open(main_c_path, 'w') as dst:
            dst.write(content)
        print(f"Restored {main_c_path} from backup")
        # Remove the backup file after successful restoration
        os.remove(backup_path)
        print(f"Cleaned up backup file {backup_path}")
    else:
        print(f"Warning: Backup file {backup_path} not found")

def update_main_c(test_calls):
    """Update src/main.c by replacing from the first comment inside main() up to 'return 0;' with generated test calls."""
    main_c_path = 'src/main.c'

    if not os.path.exists(main_c_path):
        print(f"Error: {main_c_path} not found.")
        return

    with open(main_c_path, 'r') as file:
        content = file.read()

    # Find the start of main() and its body braces
    main_sig = re.search(r'int\s+main\s*\([^)]*\)\s*\{', content)
    if not main_sig:
        print("No main() signature found; appending a new main function.")
        new_main_content = "int main() {\n    // Auto-generated test calls from CSV files\n" + "\n".join(test_calls) + "\n\n    return 0;\n}"
        with open(main_c_path, 'w') as f:
            f.write(content + "\n\n" + new_main_content)
        print(f"Generated {len(test_calls)} test calls and updated {main_c_path}")
        return

    brace_open_idx = main_sig.end() - 1  # index of '{'

    # Match braces to find the end of main()
    depth = 0
    close_idx = None
    for i in range(brace_open_idx, len(content)):
        ch = content[i]
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                close_idx = i
                break

    if close_idx is None:
        print("Could not determine the end of main(); aborting update.")
        return

    body_start = brace_open_idx + 1
    body_end = close_idx
    body = content[body_start:body_end]

    # Locate first comment inside the body (// or /* ... */)
    comment_match = re.search(r'//|/\*', body)
    # Locate the last 'return 0;' (accepts spacing)
    return_matches = list(re.finditer(r'return\s+0\s*;', body))
    return_match = return_matches[-1] if return_matches else None

    # Build the inserted block
    inserted_block = "\t// Auto-generated test calls from CSV files\n\tuartInit();\n" + "\n".join(test_calls) + "\n\n"

    if return_match:
        ret_start = return_match.start()
        if comment_match and comment_match.start() < ret_start:
            # Replace from first comment up to (but not including) 'return 0;'
            new_body = body[:comment_match.start()] + inserted_block + body[ret_start:]
        else:
            # No comment found before return; insert just before return
            new_body = body[:ret_start] + inserted_block + body[ret_start:]
    else:
        # No return 0; found — append inserted block at end of body
        print("Warning: 'return 0;' not found in main(); appending generated block at end of main body.")
        new_body = body.rstrip() + "\n\n" + inserted_block

    new_content = content[:body_start] + new_body + content[body_end:]

    with open(main_c_path, 'w') as file:
        file.write(new_content)

    print(f"Generated {len(test_calls)} test calls and updated {main_c_path}")

def generate_tests_action():
    """Generate tests before build."""
    print("Replacing main function in main.c with generated test calls...")
    
    # Backup the original main.c before modifying
    backup_main_c()
    
    csv_files = glob.glob('src/files/*.csv')
    print(csv_files)

    if not csv_files:
        print("No CSV files found in src/files/")
        return

    print(f"Found CSV files: {csv_files}")
    test_calls = generate_test_calls(csv_files, max_tests_per_operation=500)
    update_main_c(test_calls)

def post_build_callback(source, target, env):
    """PlatformIO post-build callback to restore original main.c."""
    print("Post-build: Restoring original main.c...")
    restore_main_c()

# Call generate_tests_action explicitly before build starts
generate_tests_action()

# Register as a general post-action using PlatformIO's callback system
# (We should use PlatformIO addPostAction if possible, but seems like it's not working reliably)
import atexit
atexit.register(lambda: restore_main_c() if os.path.exists('src/main.c.backup') else None)