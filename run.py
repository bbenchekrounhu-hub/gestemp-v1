# =============================================================================
#  GestEmp Pro — run.py
#  Point d'entrée de l'application
# =============================================================================

from app import create_app

app = create_app()

if __name__ == '__main__':
    print('=' * 55)
    print('  GestEmp Pro — http://localhost:5000')
    print('  /pdf/groupes    → PDF identique print_groupe')
    print('  /pdf/formateurs → PDF identique print_formateur')
    print('=' * 55)
    app.run(debug=True, host='0.0.0.0', port=5000)
