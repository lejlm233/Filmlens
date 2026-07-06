import os
import glob

def load_logo_list():
    logo_folder = 'assets/logo'
    logo_files = glob.glob(os.path.join(logo_folder, '*.png'))
    return logo_files