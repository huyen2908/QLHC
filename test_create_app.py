try:
    from app import create_app
    app = create_app()
    print("SUCCESS: App created successfully!")
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
