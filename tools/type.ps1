# Emit glyph coverage only. The binary game codec owns the palette and tile layout.
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$source=@'
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
public static class Lettering {
 public static string Render(int w,int h,string text) {
  int scale = 3;
  using (var path=new GraphicsPath())
  using (var font=new FontFamily("Arial"))
  using (var bmp=new Bitmap(scale*w,scale*h))
  using (var g=Graphics.FromImage(bmp)) {
   path.AddString(text,font,(int)FontStyle.Bold,64f,new PointF(0,0),StringFormat.GenericTypographic);
   var r=path.GetBounds();
   float sy=(h*scale-2)/r.Height;
   float sx=Math.Min(sy,(w*scale-2)/r.Width);
   using (var m=new Matrix(sx,0,0,sy,(w*scale-r.Width*sx)/2-r.X*sx,1-r.Y*sy)) path.Transform(m);
   g.SmoothingMode=SmoothingMode.AntiAlias;
   g.FillPath(Brushes.White,path);
   var a=new byte[w*h];
   for(int y=0;y<h;y++)for(int x=0;x<w;x++){
    int n=0;
    for(int v=0;v<scale;v++)for(int u=0;u<scale;u++)n+=bmp.GetPixel(x*scale+u,y*scale+v).A;
    a[y*w+x]=(byte)(n/(scale*scale));
   }
   return Convert.ToBase64String(a);
  }
 }
}
'@
Add-Type -TypeDefinition $source -ReferencedAssemblies @("System.Drawing.Common","System.Drawing.Primitives","System.ComponentModel.Primitives","System.Private.Windows.Core","System.Private.Windows.GdiPlus")
while ($null -ne ($s=[Console]::ReadLine())) {
 $a=$s.Split("`t")
 [Lettering]::Render([int]$a[0],[int]$a[1],$a[2])
}
