documents = {
    "keyerror":          "KeyError: column not found - check column names with df.columns and use correct name",
    "wrong_column":      "KeyError: column not found - check column names with df.columns and use correct name",
    "typeerror":         "TypeError: incompatible types - check data types with df.dtypes and cast if needed",
    "valueerror":        "ValueError: invalid value - validate input data before passing to function",
    "filenotfounderror": "FileNotFoundError: file missing - verify the file path exists before reading",
    "attributeerror":    "AttributeError: method not found - check object type and available methods",
    "indexerror":        "IndexError: index out of range - check list/array length before accessing index",
    "syntaxerror":       "SyntaxError: invalid syntax - check for missing quotes, brackets, or colons",
    "nameerror":         "NameError: variable not defined - ensure variable is defined before use",
    "importerror":       "ImportError: module not found - install the missing package with pip install",
    "zerodivisionerror": "ZeroDivisionError: division by zero - add a check before dividing",
    "merge":             "MergeError: column mismatch during join - verify join keys exist in both DataFrames",
    "join":              "MergeError: column mismatch during join - verify join keys exist in both DataFrames",
    "nonetype":          "NullPointerError: None value encountered - add null checks before using the value",
    "null":              "NullPointerError: None value encountered - add null checks before using the value",
}

DEFAULT = "Unknown error - review the full traceback and check the logic around the failing line"


def retrieve_similar(error_text):
    error_lower = error_text.lower()
    for keyword, suggestion in documents.items():
        if keyword in error_lower:
            return suggestion
    return DEFAULT
