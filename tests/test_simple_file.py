with open("test_output.txt", "w") as f:
    f.write("Hello from file test\n")
    try:
        import sys
        f.write(str(sys.path) + "\n")
        from agentic_system.parse_workflow.schemas import DiscourseInput
        f.write("Imported DiscourseInput\n")
    except Exception as e:
        f.write(f"Import failed: {e}\n")
