import os, sys

def download_cascade():
    target = os.path.join(os.path.dirname(__file__), 'haarcascade_frontalface_default.xml')
    if os.path.exists(target):
        print('Already exists:', target)
        return True
    urls = [
        'https://raw.githubusercontent.com/opencv/opencv/master/data/haarcascades/haarcascade_frontalface_default.xml',
        'https://github.com/opencv/opencv/raw/master/data/haarcascades/haarcascade_frontalface_default.xml',
    ]
    for url in urls:
        try:
            import urllib.request
            print('Downloading', url)
            urllib.request.urlretrieve(url, target)
            print('OK:', os.path.getsize(target), 'bytes')
            return True
        except Exception as e:
            print('Failed:', e)
    print('Cannot download cascade. Get it from:')
    print(' ', urls[0])
    print('Save to:', target)
    return False

def create_faces_dir():
    d = os.path.join(os.path.dirname(__file__), 'faces')
    os.makedirs(d, exist_ok=True)
    readme = os.path.join(d, 'README.txt')
    with open(readme, 'w', encoding='utf-8') as f:
        f.write('Place reference face images here for demo recognition.\n')
        f.write('Name files as <person_name>.jpg matching names in face_db.json\n')
        f.write('Each image should be a clear frontal face.\n')
    print('Created:', d)

def main():
    print('=== AFTA PC App Setup ===')
    create_faces_dir()
    download_cascade()
    print('Done.')

if __name__ == '__main__':
    main()
