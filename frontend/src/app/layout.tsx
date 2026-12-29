import type { ReactNode } from 'react';
export const metadata = {title:'DocuMind AI',description:'Local document intelligence'};
export default function RootLayout({children}:{children:ReactNode}) {return <html lang="en"><body style={{margin:0,background:'#0b1220',color:'#eef4ff',fontFamily:'system-ui'}}>{children}</body></html>}
