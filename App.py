import streamlit as st
import os
import subprocess
import datetime

from Agents.monitor_agent import check_failure
from Agents.fixer_agent import run_fixer, fix_code
from Rag.rag_retriever import retrieve_similar

st.set_page_config(page_title="Self-Healing Pipeline", layout="wide")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_DIR = os.path.join(BASE_DIR, "Scripts")
LOG_PATH = os.path.join(BASE_DIR, "logs", "error.log")

for key, default in {
    "run_history": [],
    "fixed_code": None,
    "original_code": None,
    "selected_file": None,
    "uploaded_files": [],
    "last_error": None,
    "fix_suggestion": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def run_single_pipeline(script_path):
    result = subprocess.run(
        ["python", script_path],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # if script crashed before writing error.log (e.g. syntax error), write stderr to log
    log_empty = not os.path.exists(LOG_PATH) or os.path.getsize(LOG_PATH) == 0
    if result.returncode != 0 and log_empty and result.stderr.strip():
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            f.write(result.stderr.strip())

    logs = check_failure()
    status = "failed" if logs else "success"
    st.session_state.run_history.append({
        "time": timestamp,
        "file": os.path.basename(script_path),
        "status": status,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode,
    })
    return logs, result


def read_code(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def classify_error(error_text):
    e = error_text.lower()
    if "keyerror" in e or "wrong_column" in e:
        return "KeyError", "A column key does not exist in the DataFrame."
    if "typeerror" in e:
        return "TypeError", "An operation was applied to an incompatible data type."
    if "valueerror" in e:
        return "ValueError", "An invalid value was passed to a function."
    if "filenotfounderror" in e:
        return "FileNotFoundError", "A required file path does not exist."
    if "attributeerror" in e:
        return "AttributeError", "An attribute or method does not exist on the object."
    if "indexerror" in e:
        return "IndexError", "A list or array index is out of range."
    if "nullpointer" in e or "nonetype" in e:
        return "NullPointerError", "A null or None value was used unexpectedly."
    if "merge" in e or "join" in e:
        return "MergeError", "Column mismatch during DataFrame merge or join."
    return "UnknownError", "Review the error log for details."


with st.sidebar:
    st.title("Pipeline Controls")
    st.markdown("---")

    st.subheader("Upload Scripts")
    uploaded = st.file_uploader(
        "Upload one or more Python scripts",
        type=["py"],
        accept_multiple_files=True
    )
    if uploaded:
        saved = []
        for uf in uploaded:
            dest = os.path.join(SCRIPTS_DIR, uf.name)
            with open(dest, "wb") as f:
                f.write(uf.read())
            saved.append(uf.name)
            if uf.name not in st.session_state.uploaded_files:
                st.session_state.uploaded_files.append(uf.name)
        st.success(f"Uploaded: {', '.join(saved)}")

    st.markdown("---")
    st.subheader("Select Script to Run")

    available = [f for f in os.listdir(SCRIPTS_DIR) if f.endswith(".py") and f != "__init__.py"]
    if available:
        st.session_state.selected_file = st.selectbox("Script", available)
    else:
        st.warning("No scripts found in Scripts/")
        st.session_state.selected_file = None

    run_selected_btn = st.button("Run Selected Script", use_container_width=True)
    run_all_btn = st.button("Run All Scripts", use_container_width=True)
    fix_btn = st.button("Fix with AI", use_container_width=True)
    rerun_btn = st.button("Re-run After Fix", use_container_width=True)
    clear_btn = st.button("Clear Logs", use_container_width=True)

    st.markdown("---")
    st.subheader("Run History")
    if st.session_state.run_history:
        for entry in reversed(st.session_state.run_history[-8:]):
            badge = "PASS" if entry["status"] == "success" else "FAIL"
            color = "green" if entry["status"] == "success" else "red"
            st.markdown(
                f"<small><span style='color:{color};font-weight:bold'>[{badge}]</span> "
                f"{entry['time']} &mdash; {entry['file']}</small>",
                unsafe_allow_html=True
            )
    else:
        st.caption("No runs yet.")


if run_selected_btn and st.session_state.selected_file:
    path = os.path.join(SCRIPTS_DIR, st.session_state.selected_file)
    with st.spinner(f"Running {st.session_state.selected_file}..."):
        logs, result = run_single_pipeline(path)
    if logs:
        st.session_state.original_code = read_code(path)
        st.session_state.fixed_code = None
        st.session_state.last_error = "\n".join(logs)
        st.session_state.fix_suggestion = None
    st.rerun()

if run_all_btn:
    scripts = [f for f in os.listdir(SCRIPTS_DIR) if f.endswith(".py") and f != "__init__.py"]
    for script in scripts:
        path = os.path.join(SCRIPTS_DIR, script)
        with st.spinner(f"Running {script}..."):
            run_single_pipeline(path)
    st.rerun()

if fix_btn:
    logs = check_failure()
    if not logs:
        st.sidebar.warning("No errors found. Run a script first.")
    else:
        path = os.path.join(SCRIPTS_DIR, st.session_state.selected_file or "pipeline.py")
        with st.spinner("Analyzing and fixing..."):
            error_text = "\n".join(logs)
            context = retrieve_similar(error_text)
            original = read_code(path)
            st.session_state.original_code = original
            st.session_state.fix_suggestion = context
            try:
                fixed = fix_code(logs, original, context)
                if not fixed or not fixed.strip():
                    st.sidebar.error("AI returned empty response. Check your API key.")
                else:
                    st.session_state.fixed_code = fixed
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(fixed)
                    try:
                        os.remove(LOG_PATH)
                    except FileNotFoundError:
                        pass
                    st.sidebar.success("Fix applied.")
            except Exception as e:
                st.sidebar.error(f"Fix failed: {e}")
        st.rerun()

if rerun_btn and st.session_state.selected_file:
    path = os.path.join(SCRIPTS_DIR, st.session_state.selected_file)
    with st.spinner("Re-running..."):
        logs, result = run_single_pipeline(path)
    st.rerun()

if clear_btn:
    try:
        open(LOG_PATH, "w").close()
    except FileNotFoundError:
        pass
    st.session_state.fixed_code = None
    st.session_state.original_code = None
    st.session_state.last_error = None
    st.session_state.fix_suggestion = None
    st.rerun()


st.title("Self-Healing Pipeline Dashboard")
st.markdown("---")

logs = check_failure()
total = len(st.session_state.run_history)
success_count = sum(1 for r in st.session_state.run_history if r["status"] == "success")
fail_count = total - success_count
success_rate = round((success_count / total) * 100) if total else 0

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Pipeline Status", "FAILED" if logs else "HEALTHY")
col2.metric("Total Runs", total)
col3.metric("Passed", success_count)
col4.metric("Failed", fail_count)
col5.metric("Success Rate", f"{success_rate}%")

st.markdown("---")

if logs:
    error_text = "\n".join(logs)
    error_type, error_desc = classify_error(error_text)

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Defect Details", "Fix Suggestion", "Code Viewer", "Run Logs", "All Scripts"
    ])

    with tab1:
        st.subheader("Defect Summary")
        c1, c2 = st.columns(2)
        c1.error(f"Error Type: {error_type}")
        c2.warning(f"Description: {error_desc}")

        st.markdown("**Raw Error Output**")
        st.code(error_text, language="bash")

        with st.expander("Error Breakdown"):
            for i, line in enumerate(logs, 1):
                st.text(f"Line {i}: {line.strip()}")

    with tab2:
        context = retrieve_similar(error_text)
        st.subheader("RAG Fix Suggestion")
        st.info(context)

        if st.session_state.fix_suggestion:
            st.markdown("**Applied Fix Context**")
            st.success(st.session_state.fix_suggestion)

    with tab3:
        st.subheader("Code Comparison")
        if st.session_state.fixed_code and st.session_state.original_code:
            c_orig, c_fixed = st.columns(2)
            with c_orig:
                st.markdown("**Original Code (Broken)**")
                st.code(st.session_state.original_code, language="python")
            with c_fixed:
                st.markdown("**Fixed Code**")
                st.code(st.session_state.fixed_code, language="python")
        else:
            current = read_code(os.path.join(SCRIPTS_DIR, st.session_state.selected_file or "pipeline.py"))
            if current:
                st.code(current, language="python")

    with tab4:
        st.subheader("Run Logs")
        if st.session_state.run_history:
            selected_run = st.selectbox(
                "Select run to inspect",
                options=range(len(st.session_state.run_history)),
                format_func=lambda i: f"{st.session_state.run_history[i]['time']} | {st.session_state.run_history[i]['file']} | {st.session_state.run_history[i]['status'].upper()}",
                index=len(st.session_state.run_history) - 1
            )
            run = st.session_state.run_history[selected_run]
            st.markdown(f"**Return Code:** `{run['returncode']}`")
            if run.get("stdout"):
                with st.expander("stdout"):
                    st.code(run["stdout"], language="bash")
            if run.get("stderr"):
                with st.expander("stderr"):
                    st.code(run["stderr"], language="bash")
        else:
            st.info("No run history yet.")

    with tab5:
        st.subheader("All Scripts in Scripts/")
        scripts = [f for f in os.listdir(SCRIPTS_DIR) if f.endswith(".py") and f != "__init__.py"]
        for script in scripts:
            path = os.path.join(SCRIPTS_DIR, script)
            with st.expander(script):
                code = read_code(path)
                if code:
                    st.code(code, language="python")
                col_run, col_dl = st.columns(2)
                with col_run:
                    if st.button(f"Run {script}", key=f"run_{script}"):
                        with st.spinner(f"Running {script}..."):
                            run_single_pipeline(path)
                        st.rerun()
                with col_dl:
                    if code:
                        st.download_button(
                            label=f"Download {script}",
                            data=code,
                            file_name=script,
                            mime="text/x-python",
                            key=f"dl_{script}"
                        )

else:
    tab1, tab2, tab3 = st.tabs(["Current Code", "Run Logs", "All Scripts"])

    with tab1:
        st.subheader("Pipeline Code")
        if st.session_state.fixed_code and st.session_state.original_code:
            c_orig, c_fixed = st.columns(2)
            with c_orig:
                st.markdown("**Original Code (Broken)**")
                st.code(st.session_state.original_code, language="python")
            with c_fixed:
                st.markdown("**Fixed Code**")
                st.code(st.session_state.fixed_code, language="python")
        else:
            current = read_code(os.path.join(SCRIPTS_DIR, st.session_state.selected_file or "pipeline.py"))
            if current:
                st.code(current, language="python")
            else:
                st.info("Upload a script or select one from the sidebar.")

    with tab2:
        st.subheader("Run Logs")
        if st.session_state.run_history:
            selected_run = st.selectbox(
                "Select run",
                options=range(len(st.session_state.run_history)),
                format_func=lambda i: f"{st.session_state.run_history[i]['time']} | {st.session_state.run_history[i]['file']} | {st.session_state.run_history[i]['status'].upper()}",
                index=len(st.session_state.run_history) - 1
            )
            run = st.session_state.run_history[selected_run]
            st.markdown(f"**Return Code:** `{run['returncode']}`")
            if run.get("stdout"):
                with st.expander("stdout"):
                    st.code(run["stdout"], language="bash")
            if run.get("stderr"):
                with st.expander("stderr"):
                    st.code(run["stderr"], language="bash")
        else:
            st.info("No runs yet.")

    with tab3:
        st.subheader("All Scripts in Scripts/")
        scripts = [f for f in os.listdir(SCRIPTS_DIR) if f.endswith(".py") and f != "__init__.py"]
        for script in scripts:
            path = os.path.join(SCRIPTS_DIR, script)
            with st.expander(script):
                code = read_code(path)
                if code:
                    st.code(code, language="python")
                col_run, col_dl = st.columns(2)
                with col_run:
                    if st.button(f"Run {script}", key=f"run2_{script}"):
                        with st.spinner(f"Running {script}..."):
                            run_single_pipeline(path)
                        st.rerun()
                with col_dl:
                    if code:
                        st.download_button(
                            label=f"Download {script}",
                            data=code,
                            file_name=script,
                            mime="text/x-python",
                            key=f"dl2_{script}"
                        )
