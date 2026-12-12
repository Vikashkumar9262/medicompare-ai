from io import BytesIO

def extract_text(data):
    from PIL import Image,ImageOps,ImageFilter
    import pytesseract,os
    Image.MAX_IMAGE_PIXELS=12_000_000
    if os.getenv('TESSERACT_CMD'):pytesseract.pytesseract.tesseract_cmd=os.environ['TESSERACT_CMD']
    with Image.open(BytesIO(data)) as im:
        if im.format not in {'PNG','JPEG','WEBP'} or im.width*im.height>12_000_000:raise ValueError('unsupported image or size')
        image=ImageOps.autocontrast(ImageOps.grayscale(ImageOps.exif_transpose(im)))
        image.thumbnail((2200,2200))
        if max(image.size)<1100:
            scale=min(2,1100/max(image.size));image=image.resize((round(image.width*scale),round(image.height*scale)))
        image=image.filter(ImageFilter.SHARPEN)
        return pytesseract.image_to_string(image,config='--psm 11',timeout=20).strip()[:4000]
