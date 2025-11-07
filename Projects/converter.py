#!/usr/bin/env python3
"""
PlatformIO Pre-Build Script: Float Literal Converter

This script:
1. Preprocesses C sources using gcc -E to expand macros/includes
2. Converts float literals to hexadecimal representations
3. Uses the converted code for compilation

Usage as PlatformIO extra script:
    Add to platformio.ini:
    extra_scripts = pre:converter.py
"""

import re
import struct
import sys
import os
import subprocess
from pathlib import Path
from SCons.Script import DefaultEnvironment
Import("env")


try:
    import hub_float
    HUB_FLOAT_AVAILABLE = True
except ImportError:
    HUB_FLOAT_AVAILABLE = False
    # Try to install HUBSim if not available
    # Note: This may fail in externally-managed Python environments
    # In that case, manually install with: pip install --user git+https://github.com/HUBFormat/HUBSim.git
    try:
        import subprocess
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "--user",
             "git+https://github.com/HUBFormat/HUBSim.git"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        import hub_float
        HUB_FLOAT_AVAILABLE = True
    except:
        # Silent fallback to IEEE 754
        pass


def float_to_hex(f):
    """Convert a float to its hexadecimal representation as byte array."""
    if HUB_FLOAT_AVAILABLE:
        # Use hub_float to get hex representation
        hf = hub_float.HubFloat(f)
        hex_str = hf.to_hex_string()
        # Convert to byte array format
        hex_int = int(hex_str, 16)
    else:
        # Fallback to standard IEEE 754 conversion
        packed = struct.pack('>f', f)
        hex_int = struct.unpack('>I', packed)[0]
    
    packed = struct.pack('<I', hex_int)
    hex_bytes = ', '.join(f'0x{b:02x}' for b in packed)
    return hex_bytes

def float_to_hex_compact(f):
    """Convert a float to compact hexadecimal representation."""
    if HUB_FLOAT_AVAILABLE:
        # Use hub_float to get hex representation
        hf = hub_float.HubFloat(f)
        hex_str = hf.to_hex_string()
    else:
        # Fallback to standard IEEE 754 conversion
        packed = struct.pack('>f', f)
        hex_int = struct.unpack('>I', packed)[0]
        hex_str = f'0x{hex_int:08x}'
    return hex_str

def process_array_initialization(array_code, use_memcpy, temp_var_counter, in_function=True):
    """
    Process array initialization and replace float literals.
    Returns a dict with 'code' and 'counter' keys.
    """
    # Find all float literals in the array initialization
    # Pattern matches floats like: 0.0f, 1.0, 2.5e-3, etc.
    float_literal_pattern = r'([-+]?[0-9]*\.[0-9]+(?:[eE][-+]?[0-9]+)?|[+-]?[0-9]+[eE][-+]?[0-9]+)[fFlL]?'
    
    # Extract the float literals and their positions
    matches = list(re.finditer(float_literal_pattern, array_code))
    
    # Filter matches to only those inside braces
    brace_depth = 0
    valid_matches = []
    for i, char in enumerate(array_code):
        if char == '{':
            brace_depth += 1
        elif char == '}':
            brace_depth -= 1
        
        # Check if any match starts at this position and is inside braces
        for match in matches:
            if match.start() == i and brace_depth > 0:
                # Additional check: make sure it's not part of a type declaration
                # Look backwards to see if it's after 'float' keyword
                before = array_code[:i].strip()
                if not before.endswith('float'):
                    valid_matches.append(match)
    
    if not valid_matches:
        return {'code': array_code, 'counter': temp_var_counter}
    
    # Get the indentation from the first line
    indent = re.match(r'^(\s*)', array_code).group(1)
    
    # Create temp variable declarations
    temp_vars = []
    replacements = {}
    
    for match in valid_matches:
        float_str = match.group(1)
        try:
            float_value = float(float_str)
            temp_var_name = f'temp_float_{temp_var_counter}'
            temp_var_counter += 1
            
            if use_memcpy:
                hex_value = float_to_hex(float_value)
                temp_decl = f'{indent}float {temp_var_name};\n'
                temp_decl += f'{indent}memcpy(&{temp_var_name}, (unsigned char[]){{{hex_value}}}, sizeof(float));'
            else:
                # Use different approach depending on scope
                hex_value_compact = float_to_hex_compact(float_value)
                if in_function:
                    # Inside function: use union compound literal
                    temp_decl = f'{indent}float {temp_var_name} = ((union {{unsigned int i; float f;}}){{{hex_value_compact}}}).f;'
                else:
                    # Global scope: use union with macro
                    temp_decl = f'{indent}static union {{ unsigned int i; float f; }} __{temp_var_name}_union = {{ .i = {hex_value_compact} }};\n'
                    temp_decl += f'{indent}#define {temp_var_name} (__{temp_var_name}_union.f)'
            
            temp_vars.append(temp_decl)
            replacements[match.start()] = (match.end(), temp_var_name)
        except ValueError:
            continue
    
    # Build the modified array code
    modified_array = []
    last_pos = 0
    for start_pos in sorted(replacements.keys()):
        end_pos, temp_var_name = replacements[start_pos]
        modified_array.append(array_code[last_pos:start_pos])
        modified_array.append(temp_var_name)
        last_pos = end_pos
    modified_array.append(array_code[last_pos:])
    
    # Combine temp variables and modified array code
    result = '\n'.join(temp_vars)
    if result:
        result += '\n'
    result += ''.join(modified_array)
    
    return {'code': result, 'counter': temp_var_counter}

def parse_and_replace_floats(c_code, use_memcpy=False):
    """
    Parse C code and replace float literals with hex operations.
    
    Handles three cases:
    1. Float declarations with assignments: float a = 2.3;
       -> With memcpy: float a; memcpy(&a, (unsigned char[]){...}, sizeof(float));
       -> Without memcpy: float a = *(float*)&(unsigned int){0x...};
    2. Float array declarations with initializer lists: float arr[2] = {1.0f, 2.0f};
       -> Replaces each float literal in the initializer list
    3. Float literals in expressions: if (a > 3.2)
       -> Replaced with: float temp_var = ...; if (a > temp_var)
    
    NOTE: This function processes preprocessed code, so we need to be careful
    not to replace things that look like floats but aren't (e.g., in comments,
    strings, or line markers from the preprocessor).
    """
    lines = c_code.split('\n')
    output_lines = []
    temp_var_counter = 0
    in_array_init = False
    array_init_buffer = []
    in_function = False  # Track if we're inside a function
    
    for line in lines:
        # Track function scope (simple heuristic: functions start with '{' at end of line after parameters)
        # This helps us know if we can use compound literals or need pointer casts
        if re.match(r'^[^/]*\)\s*{?\s*$', line) and '(' in line and not line.strip().startswith('//'):
            # Likely a function definition
            if '{' in line:
                in_function = True
        
        # Track opening/closing braces for function scope
        if in_function:
            # Simple brace counting (not perfect but good enough for preprocessed code)
            if line.count('{') > line.count('}'):
                pass  # Still in function
            elif line.count('}') > line.count('{'):
                # Check if this closes the function
                if line.strip() == '}' or line.strip().startswith('}'):
                    in_function = False
        
        # Check if we're starting or continuing a multi-line array initialization
        if in_array_init:
            array_init_buffer.append(line)
            # Check if this line closes the array initialization
            if '};' in line:
                # Process the complete array initialization
                full_array_init = '\n'.join(array_init_buffer)
                processed = process_array_initialization(full_array_init, use_memcpy, temp_var_counter, in_function)
                output_lines.append(processed['code'])
                temp_var_counter = processed['counter']
                in_array_init = False
                array_init_buffer = []
            continue
        
        # Check if this line starts an array initialization
        # Pattern: float identifier[...] = { OR float identifier[][] = {
        array_init_pattern = r'^\s*float\s+\w+\s*\[.*?\]\s*=\s*\{'
        if re.search(array_init_pattern, line):
            array_init_buffer.append(line)
            # Check if it's a single-line array initialization
            if '};' in line:
                # Process single-line array
                processed = process_array_initialization(line, use_memcpy, temp_var_counter, in_function)
                output_lines.append(processed['code'])
                temp_var_counter = processed['counter']
                array_init_buffer = []
            else:
                # Multi-line array initialization
                in_array_init = True
            continue
        
        # Case 1: Float declaration with assignment
        # Pattern: float identifier = number; (supports scientific notation, suffixes, and casts like (float))
        float_decl_pattern = r'^(\s*)float\s+(\w+)\s*=\s*(?:\(float\)\s*)?([-+]?[0-9]*\.[0-9]+(?:[eE][-+]?[0-9]+)?|[+-]?[0-9]+[eE][-+]?[0-9]+)[fFlL]?\s*;'
        match = re.match(float_decl_pattern, line)
        
        if match:
            indent = match.group(1)
            var_name = match.group(2)
            float_value = float(match.group(3))
            
            if use_memcpy:
                hex_value = float_to_hex(float_value)
                # Create replacement with memcpy using byte array
                replacement = f'{indent}float {var_name};\n'
                replacement += f'{indent}memcpy(&{var_name}, (unsigned char[]){{{hex_value}}}, sizeof(float));'
            else:
                # Use different approach depending on scope
                hex_value_compact = float_to_hex_compact(float_value)
                if in_function:
                    # Inside function: use union compound literal (works as initializer)
                    replacement = f'{indent}float {var_name} = ((union {{unsigned int i; float f;}}){{{hex_value_compact}}}).f;'
                else:
                    # Global scope: Use a union and initialize its integer member (which IS constant)
                    # Then define a macro to access the float member
                    replacement = f'{indent}static union {{ unsigned int i; float f; }} __{var_name}_union = {{ .i = {hex_value_compact} }};\n'
                    replacement += f'{indent}#define {var_name} (__{var_name}_union.f)'
            
            output_lines.append(replacement)
            continue
        
        # Case 2: Float literals in expressions
        # Find all float literals in the line (not in declarations)
        if 'float' not in line or '=' not in line.split('//')[0].split('float')[0]:
            # Look for float literals in expressions (supports scientific notation and suffixes)
            float_literal_pattern = r'\b([-+]?[0-9]*\.[0-9]+(?:[eE][-+]?[0-9]+)?|[+-]?[0-9]+[eE][-+]?[0-9]+)[fFlL]?'
            matches = list(re.finditer(float_literal_pattern, line))
            
            if matches:
                # Need to add temp variables before this line
                temp_vars = []
                modified_line = line
                offset = 0
                
                for match in matches:
                    # Extract the numeric part (group 1) without the suffix
                    float_str = match.group(1)
                    float_value = float(float_str)
                    temp_var_name = f'temp_float_{temp_var_counter}'
                    temp_var_counter += 1
                    
                    # Get indentation from current line
                    indent = re.match(r'^(\s*)', line).group(1)
                    
                    if use_memcpy:
                        hex_value = float_to_hex(float_value)
                        # Create temp variable declaration using byte array
                        temp_decl = f'{indent}float {temp_var_name};\n'
                        temp_decl += f'{indent}memcpy(&{temp_var_name}, (unsigned char[]){{{hex_value}}}, sizeof(float));'
                    else:
                        # Use different approach depending on scope
                        hex_value_compact = float_to_hex_compact(float_value)
                        if in_function:
                            # Inside function: use union compound literal
                            temp_decl = f'{indent}float {temp_var_name} = ((union {{unsigned int i; float f;}}){{{hex_value_compact}}}).f;'
                        else:
                            # Global scope: use union with macro
                            temp_decl = f'{indent}static union {{ unsigned int i; float f; }} __{temp_var_name}_union = {{ .i = {hex_value_compact} }};\n'
                            temp_decl += f'{indent}#define {temp_var_name} (__{temp_var_name}_union.f)'
                    
                    temp_vars.append(temp_decl)
                    
                    # Replace the literal with temp variable in the original line
                    # match.group(0) includes the suffix, match.group(1) is just the number
                    start = match.start() + offset
                    end = match.end() + offset
                    modified_line = modified_line[:start] + temp_var_name + modified_line[end:]
                    offset += len(temp_var_name) - len(match.group(0))
                
                # Add all temp variable declarations before the modified line
                for temp_decl in temp_vars:
                    output_lines.append(temp_decl)
                output_lines.append(modified_line)
                continue
        
        # No replacements needed
        output_lines.append(line)
    
    return '\n'.join(output_lines)


# PlatformIO Integration


def preprocess_with_gcc(filepath, gcc_flags=None):
    """
    Run gcc -E (preprocessor) on a C file.
    
    Args:
        filepath: Path to the C source file
        gcc_flags: Additional flags to pass to gcc (list of strings)
    
    Returns:
        Preprocessed code as string, or None if preprocessing failed
    """
    if gcc_flags is None:
        gcc_flags = []
    
    try:
        # Run gcc -E to preprocess the file
        cmd = ['gcc', '-E'] + gcc_flags + [filepath]
        print(f"Running preprocessor: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"Error preprocessing {filepath}: {e}")
        print(f"gcc stderr: {e.stderr}")
        return None
    except FileNotFoundError:
        print("Error: gcc not found. Please install gcc or specify a different compiler.")
        return None


def process_source_files(src_dir, use_memcpy=False, backup=True, use_preprocessor=True, gcc_flags=None):
    """
    Process all C source files in the given directory.
    
    Args:
        src_dir: Directory containing source files
        use_memcpy: Whether to use memcpy or pointer cast approach
        backup: Whether to create backup files before modifying
        use_preprocessor: Whether to run gcc -E first (recommended)
        gcc_flags: Additional flags to pass to gcc preprocessor
    
    Returns:
        List of processed files
    """
    processed_files = []
    
    for root, dirs, files in os.walk(src_dir):
        for filename in files:
            if filename.endswith(('.c', '.cpp')):
                filepath = os.path.join(root, filename)
                
                # Read original file
                with open(filepath, 'r') as f:
                    original_code = f.read()
                
                # Step 1: Optionally preprocess with gcc -E
                if use_preprocessor:
                    preprocessed_code = preprocess_with_gcc(filepath, gcc_flags)
                    if preprocessed_code is None:
                        print(f"Skipping {filepath} due to preprocessing errors")
                        continue
                    code_to_process = preprocessed_code
                else:
                    code_to_process = original_code
                
                # Step 2: Process the code (preprocessed or original)
                converted_code = parse_and_replace_floats(code_to_process, use_memcpy)
                
                # Only modify if there were changes
                if converted_code != original_code:
                    if backup:
                        backup_path = filepath + '.backup'
                        with open(backup_path, 'w') as f:
                            f.write(original_code)
                        print(f"Created backup: {backup_path}")
                    
                    with open(filepath, 'w') as f:
                        f.write(converted_code)
                    
                    processed_files.append(filepath)
                    print(f"Processed: {filepath}")
    
    return processed_files


# PlatformIO Integration
def preprocess_and_convert(source, target, env):
    """
    PlatformIO pre-build callback:
    1. Rename original src/ to src_bak/ (unchanged backup)
    2. Create NEW src/ with converted files
    3. Build uses the new src/
    4. After build: remove src/ and rename src_bak/ back to src/
    """
    if hasattr(env, '_converter_executed'):
        print("Converter already executed, skipping.")
        return
    env._converter_executed = True
    
    print("=" * 70)
    print("Running Float Literal Converter...")
    print("=" * 70)
    
    # Setup directories
    proj_dir = Path(env.subst("$PROJECT_DIR"))
    src_dir = proj_dir / "src"
    src_bak_dir = proj_dir / "src_bak"
    
    # Clean up any leftover backup directory from previous interrupted builds
    if src_bak_dir.exists():
        import shutil
        shutil.rmtree(src_bak_dir)
    
    # Rename original src/ to src_bak/ (this is the untouched backup)
    print(f"Backing up: {src_dir} -> {src_bak_dir}")
    src_dir.rename(src_bak_dir)
    
    # Create NEW src/ directory for converted files
    src_dir.mkdir(parents=True, exist_ok=True)
    
    # Get configuration
    use_memcpy = env.GetProjectOption("custom_float_use_memcpy", "false").lower() == "true"
    
    # Find all C sources from backup directory
    sources = list(src_bak_dir.glob("*.c"))
    
    if not sources:
        print("No C source files found to process")
        # Restore original directory
        src_dir.rmdir()
        src_bak_dir.rename(src_dir)
        print("=" * 70)
        return
    
    print(f"Processing {len(sources)} source file(s)...")
    
    # Build preprocessing command components
    cc = env.subst("$CC")
    ccflags = env.subst("$CCFLAGS")
    cflags = env.subst("$CFLAGS")
    cppflags = env.subst("$CPPFLAGS")
    
    # Build defines manually
    defines = " ".join([f'-D{d}' if isinstance(d, str) else f'-D{d[0]}={d[1]}' 
                        for d in env.get("CPPDEFINES", [])])
    
    # Build includes manually from CPPPATH
    includes = " ".join([f'-I"{p}"' for p in env.get("CPPPATH", []) 
                        if not str(p).startswith("$")])
    
    # Get ccflags_list and filter out -include for preprocessing
    ccflags_list = env.get('CCFLAGS', [])
    if isinstance(ccflags_list, str):
        ccflags_list = ccflags_list.split()
    
    # Filter out -include flags for preprocessing to avoid duplicate includes in preprocessed code
    preprocess_ccflags = []
    skip_next = False
    for flag in ccflags_list:
        if skip_next:
            skip_next = False
            continue
        if flag == '-include':
            skip_next = True
            continue
        if flag.startswith('-include'):
            continue
        preprocess_ccflags.append(flag)
    
    for src_file in sources:
        print(f"  [1/3] Preprocessing: {src_file.name}")
        
        # Step 1: Preprocess with gcc -E to fully expand everything
        # Use -P to suppress line markers
        # This will expand ALL includes and macros
        pre_file = src_dir / f"{src_file.stem}_preprocessed.c"
        preprocess_cmd = f'{cc} -E -P {ccflags} {cflags} {cppflags} {defines} {includes} -o "{pre_file}" "{src_file}"'
        
        result = env.Execute(preprocess_cmd)
        if result != 0:
            print(f"ERROR: Preprocessing failed for {src_file.name}")
            from SCons.Script import Exit
            Exit(1)
        
        print(f"  [2/3] Converting floats: {src_file.name}")
        
        # Step 2: Read preprocessed code
        with open(pre_file, 'r') as f:
            preprocessed_code = f.read()
        
        # Step 2.5: Remove problematic duplicate definitions that cause conflicts
        # Filter out typedef redefinitions that conflict with compiler built-ins
        lines = preprocessed_code.split('\n')
        filtered_lines = []
        skip_typedef = False
        brace_depth = 0
        
        for i, line in enumerate(lines):
            # Track brace depth in typedef structs
            if skip_typedef:
                brace_depth += line.count('{') - line.count('}')
                if brace_depth <= 0 and (';' in line or '}' in line):
                    skip_typedef = False
                continue
            
            # Skip typedef max_align_t and similar problematic typedefs
            # Pattern: typedef ... { ... } max_align_t;
            if 'typedef' in line and 'max_align_t' in line:
                # This line contains both typedef and max_align_t, skip it
                if '{' in line:
                    brace_depth = line.count('{') - line.count('}')
                    if brace_depth > 0:
                        skip_typedef = True
                continue
            
            # Check for typedef struct that ends with max_align_t
            if skip_typedef or ('typedef' in line and '{' in line):
                # Check next few lines for max_align_t
                lookahead = '\n'.join(lines[i:min(i+10, len(lines))])
                if 'max_align_t' in lookahead or '__size_t' in lookahead:
                    brace_depth = line.count('{') - line.count('}')
                    if brace_depth > 0:
                        skip_typedef = True
                    continue
            
            # Also skip single-line typedefs with these names
            if 'typedef' in line and ('__size_t' in line or '__mbstate_t' in line) and ';' in line:
                continue
            
            filtered_lines.append(line)
        
        preprocessed_code = '\n'.join(filtered_lines)
        
        # Step 3: Convert float literals in preprocessed code
        converted_code = parse_and_replace_floats(preprocessed_code, use_memcpy)
        
        # Step 4: Add necessary includes and header comment
        header_comment = (
            "/* THIS FILE IS AUTO-GENERATED AND PREPROCESSED - DO NOT EDIT MANUALLY */\n"
            "/* Original source has been preprocessed with gcc -E and float literals converted */\n\n"
        )
        
        # Only add string.h if using memcpy
        if use_memcpy:
            header_comment += "#include <string.h>  /* For memcpy used in float conversion */\n\n"
        
        converted_code = header_comment + converted_code
        
        print(f"  [3/3] Writing output: {src_file.name}")
        
        # Step 5: Write final converted code to src/
        final_file = src_dir / src_file.name
        with open(final_file, 'w') as f:
            f.write(converted_code)
        
        # Remove intermediate preprocessed file
        pre_file.unlink()
        
        print(f"  ✓ Generated: {final_file.name}")
    
    # Copy any other files from src_bak/ to src/ (headers, etc.)
    for item in src_bak_dir.glob("*"):
        if item.is_file() and not item.name.endswith('.c'):
            import shutil
            shutil.copy2(item, src_dir / item.name)
    
    print(f"\n✓ Converted files written to: {src_dir}")
    print(f"✓ Original sources (unchanged) backed up to: {src_bak_dir}")
    
    # IMPORTANT: Remove -include flags from CCFLAGS to avoid re-including already expanded headers
    # The preprocessed files already have all headers expanded
    ccflags_list = env.get('CCFLAGS', [])
    if isinstance(ccflags_list, str):
        ccflags_list = ccflags_list.split()
    
    # Filter out -include flags
    new_ccflags = []
    skip_next = False
    for flag in ccflags_list:
        if skip_next:
            skip_next = False
            continue
        if flag == '-include':
            skip_next = True  # Skip next item (the file to include)
            continue
        if flag.startswith('-include'):
            continue  # Skip combined -includeXXX flags
        new_ccflags.append(flag)
    
    env.Replace(CCFLAGS=new_ccflags)
    print(f"✓ Removed -include flags from compilation (headers already expanded)")
    
    print("=" * 70)

# Function to cleanup and restore original sources after build
_restoration_done = [False]  # Use list to make it mutable in nested function

def cleanup_and_restore():
    """Restore original src/ directory from src_bak/ after build."""
    # Only restore once
    if _restoration_done[0]:
        return
        
    import shutil
    from pathlib import Path
    
    proj_dir = Path(env.subst("$PROJECT_DIR"))
    src_dir = proj_dir / "src"
    src_bak_dir = proj_dir / "src_bak"
    
    if src_bak_dir.exists():
        _restoration_done[0] = True
        
        print("\n" + "=" * 70)
        print("Restoring original source directory...")
        print("=" * 70)
        
        # Remove converted src/ directory
        if src_dir.exists():
            shutil.rmtree(src_dir)
            print(f"✓ Removed: {src_dir} (converted)")
        
        # Restore original src/ directory from backup
        src_bak_dir.rename(src_dir)
        print(f"✓ Restored: {src_dir} from src_bak/")
        
        print("=" * 70 + "\n")
    else:
        # Debug: src_bak doesn't exist
        if not _restoration_done[0]:
            print(f"\nNote: {src_bak_dir} not found, restoration may have already occurred.")

# Call the converter immediately when the script is imported
# This ensures it runs before any compilation starts
preprocess_and_convert(None, None, env)

# Add post-action after building the final ELF to cleanup and restore
# Note: This may not always run if build fails, so we also use atexit
build_dir = env.subst("$BUILD_DIR")
prog_path = f"{build_dir}/${{PROGNAME}}.elf"
env.AddPostAction(prog_path, lambda target, source, env: cleanup_and_restore())

# Register cleanup with atexit to ensure it runs even if build fails
import atexit
atexit.register(cleanup_and_restore)
