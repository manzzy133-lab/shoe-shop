import os
import subprocess
import sys


def compile_ui_files():

    try:
        subprocess.run(['pyuic5', '--version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Ошибка: pyuic5 не найден!")
        print("Установите PyQt5: pip install PyQt5")
        return False

    if not os.path.exists('forms'):
        os.makedirs('forms')

    ui_dir = 'ui'
    if not os.path.exists(ui_dir):
        print(f"Ошибка: Папка {ui_dir} не найдена!")
        return False

    ui_files = [f for f in os.listdir(ui_dir) if f.endswith('.ui')]

    if not ui_files:
        print(f"В папке {ui_dir} нет .ui файлов!")
        return False

    for ui_file in ui_files:
        filename = os.path.splitext(ui_file)[0]
        input_path = os.path.join(ui_dir, ui_file)
        output_path = os.path.join('forms', f'{filename}.py')

        print(f"Компиляция {ui_file}...")

        try:
            subprocess.run(['pyuic5', input_path, '-o', output_path], check=True)
            print(f"  -> {filename}.py")
        except subprocess.CalledProcessError as e:
            print(f"  Ошибка при компиляции {ui_file}: {e}")
            return False

    print(f"\nГотово! Скомпилировано {len(ui_files)} файлов в папке forms/")
    return True

if __name__ == "__main__":
    print("=" * 50)
    print("КОМПИЛЯЦИЯ UI ФАЙЛОВ")
    print("=" * 50)

    success = compile_ui_files()

    if success:
        print("\nКомпиляция завершена успешно!")
    else:
        print("\nКомпиляция завершена с ошибками!")
        sys.exit(1)